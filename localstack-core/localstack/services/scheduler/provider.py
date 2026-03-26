import json
import logging
import random
import re
import time
from datetime import datetime, timezone as dt_timezone
from typing import Optional
from zoneinfo import ZoneInfo

from moto.scheduler import scheduler_backends
from moto.scheduler.models import EventBridgeSchedulerBackend

from localstack.aws.api import RequestContext
from localstack.aws.api.scheduler import (
    ActionAfterCompletion,
    CreateScheduleGroupOutput,
    CreateScheduleOutput,
    DeleteScheduleGroupOutput,
    DeleteScheduleOutput,
    Description,
    FlexibleTimeWindow,
    FlexibleTimeWindowMode,
    GetScheduleGroupOutput,
    GetScheduleOutput,
    ListScheduleGroupsOutput,
    ListSchedulesOutput,
    ListTagsForResourceOutput,
    MaxResults,
    Name,
    NamePrefix,
    NextToken,
    ScheduleExpression,
    ScheduleExpressionTimezone,
    ScheduleGroupName,
    ScheduleGroupNamePrefix,
    SchedulerApi,
    ScheduleState,
    TagList,
    TagResourceArn,
    TagResourceOutput,
    Target,
    UntagResourceOutput,
    UpdateScheduleOutput,
    ValidationException,
)
from localstack.services.events.rule import RULE_SCHEDULE_CRON_REGEX, RULE_SCHEDULE_RATE_REGEX
from localstack.services.events.scheduler import JobScheduler, convert_schedule_to_cron
from localstack.services.events.target import TargetSenderFactory
from localstack.services.moto import call_moto
from localstack.services.plugins import ServiceLifecycleHook
from localstack.services.scheduler.models import scheduler_stores
from localstack.utils.aws.arns import parse_arn
from localstack.utils.run import FuncThread
from localstack.utils.strings import long_uid
from localstack.utils.time import TIMESTAMP_FORMAT_TZ, timestamp
from localstack.utils.xray.trace_header import TraceHeader

LOG = logging.getLogger(__name__)

AT_REGEX = (
    r"^at[(](19|20)\d\d-(0[1-9]|1[012])-([012]\d|3[01])T([01]\d|2[0-3]):([0-5]\d):([0-5]\d)[)]$"
)
RULE_SCHEDULE_AT_REGEX = re.compile(AT_REGEX)


class SchedulerProvider(SchedulerApi, ServiceLifecycleHook):
    """EventBridge Scheduler provider with schedule execution support."""

    def __init__(self):
        super().__init__()
        # Track one-time "at" schedule threads
        self._at_schedule_threads = {}

    def on_before_start(self):
        """Start the job scheduler for recurring schedules."""
        JobScheduler.start()

    def on_before_stop(self):
        """Cleanup scheduled jobs and threads."""
        JobScheduler.shutdown()
        # Cancel all "at" schedule threads
        for thread in self._at_schedule_threads.values():
            if thread.is_alive():
                # Note: FuncThread doesn't have a clean stop mechanism
                # Threads will naturally complete when the schedule time arrives
                pass
        self._at_schedule_threads.clear()

    @staticmethod
    def get_store(context: RequestContext):
        """Get the scheduler store for the current account and region."""
        return scheduler_stores[context.account_id][context.region]

    def create_schedule(
        self,
        context: RequestContext,
        flexible_time_window: FlexibleTimeWindow,
        name: Name,
        schedule_expression: ScheduleExpression,
        target: Target,
        action_after_completion: ActionAfterCompletion | None = None,
        client_token: Optional[str] = None,
        description: Description | None = None,
        end_date: Optional[datetime] = None,
        group_name: ScheduleGroupName | None = None,
        kms_key_arn: Optional[str] = None,
        schedule_expression_timezone: ScheduleExpressionTimezone | None = None,
        start_date: Optional[datetime] = None,
        state: ScheduleState | None = None,
        **kwargs,
    ) -> CreateScheduleOutput:
        """Create a schedule and register it for execution."""
        # Validate schedule expression
        _validate_schedule_expression(schedule_expression)

        # Call moto to create the schedule
        result = call_moto(context)

        # Register the schedule for execution if enabled
        if state != ScheduleState.DISABLED:
            self._register_schedule(
                context,
                name,
                schedule_expression,
                target,
                flexible_time_window,
                schedule_expression_timezone,
                start_date,
                end_date,
                action_after_completion,
                group_name,
            )

        return result

    def update_schedule(
        self,
        context: RequestContext,
        flexible_time_window: FlexibleTimeWindow,
        name: Name,
        schedule_expression: ScheduleExpression,
        target: Target,
        action_after_completion: ActionAfterCompletion | None = None,
        client_token: Optional[str] = None,
        description: Description | None = None,
        end_date: Optional[datetime] = None,
        group_name: ScheduleGroupName | None = None,
        kms_key_arn: Optional[str] = None,
        schedule_expression_timezone: ScheduleExpressionTimezone | None = None,
        start_date: Optional[datetime] = None,
        state: ScheduleState | None = None,
        **kwargs,
    ) -> UpdateScheduleOutput:
        """Update a schedule and re-register it for execution."""
        # Validate schedule expression
        _validate_schedule_expression(schedule_expression)

        # Cancel existing schedule
        self._cancel_schedule(context, name, group_name)

        # Call moto to update the schedule
        result = call_moto(context)

        # Re-register the schedule if enabled
        if state != ScheduleState.DISABLED:
            self._register_schedule(
                context,
                name,
                schedule_expression,
                target,
                flexible_time_window,
                schedule_expression_timezone,
                start_date,
                end_date,
                action_after_completion,
                group_name,
            )

        return result

    def delete_schedule(
        self,
        context: RequestContext,
        name: Name,
        client_token: Optional[str] = None,
        group_name: ScheduleGroupName | None = None,
        **kwargs,
    ) -> DeleteScheduleOutput:
        """Delete a schedule and cancel its execution."""
        # Cancel the schedule
        self._cancel_schedule(context, name, group_name)

        # Call moto to delete the schedule
        return call_moto(context)

    def get_schedule(
        self,
        context: RequestContext,
        name: Name,
        group_name: ScheduleGroupName | None = None,
        **kwargs,
    ) -> GetScheduleOutput:
        """Get schedule details."""
        return call_moto(context)

    def list_schedules(
        self,
        context: RequestContext,
        group_name: ScheduleGroupName | None = None,
        max_results: MaxResults | None = None,
        name_prefix: NamePrefix | None = None,
        next_token: NextToken | None = None,
        state: ScheduleState | None = None,
        **kwargs,
    ) -> ListSchedulesOutput:
        """List schedules."""
        return call_moto(context)

    def create_schedule_group(
        self,
        context: RequestContext,
        name: ScheduleGroupName,
        client_token: Optional[str] = None,
        tags: TagList | None = None,
        **kwargs,
    ) -> CreateScheduleGroupOutput:
        """Create a schedule group."""
        return call_moto(context)

    def delete_schedule_group(
        self,
        context: RequestContext,
        name: ScheduleGroupName,
        client_token: Optional[str] = None,
        **kwargs,
    ) -> DeleteScheduleGroupOutput:
        """Delete a schedule group."""
        return call_moto(context)

    def get_schedule_group(
        self, context: RequestContext, name: ScheduleGroupName, **kwargs
    ) -> GetScheduleGroupOutput:
        """Get schedule group details."""
        return call_moto(context)

    def list_schedule_groups(
        self,
        context: RequestContext,
        max_results: MaxResults | None = None,
        name_prefix: ScheduleGroupNamePrefix | None = None,
        next_token: NextToken | None = None,
        **kwargs,
    ) -> ListScheduleGroupsOutput:
        """List schedule groups."""
        return call_moto(context)

    def list_tags_for_resource(
        self, context: RequestContext, resource_arn: TagResourceArn, **kwargs
    ) -> ListTagsForResourceOutput:
        """List tags for a resource."""
        return call_moto(context)

    def tag_resource(
        self, context: RequestContext, resource_arn: TagResourceArn, tags: TagList, **kwargs
    ) -> TagResourceOutput:
        """Tag a resource."""
        return call_moto(context)

    def untag_resource(
        self, context: RequestContext, resource_arn: TagResourceArn, tag_keys: list, **kwargs
    ) -> UntagResourceOutput:
        """Untag a resource."""
        return call_moto(context)

    def _register_schedule(
        self,
        context: RequestContext,
        name: Name,
        schedule_expression: ScheduleExpression,
        target: Target,
        flexible_time_window: FlexibleTimeWindow,
        schedule_expression_timezone: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        action_after_completion: Optional[ActionAfterCompletion] = None,
        group_name: Optional[ScheduleGroupName] = None,
    ):
        """Register a schedule for execution."""
        store = self.get_store(context)
        schedule_key = self._get_schedule_key(name, group_name)

        # Check if it's an "at" expression (one-time schedule)
        if RULE_SCHEDULE_AT_REGEX.match(schedule_expression):
            self._register_at_schedule(
                context,
                name,
                schedule_expression,
                target,
                flexible_time_window,
                schedule_expression_timezone,
                start_date,
                end_date,
                action_after_completion,
                group_name,
                schedule_key,
            )
        else:
            # Recurring schedule (cron or rate)
            self._register_recurring_schedule(
                context,
                name,
                schedule_expression,
                target,
                flexible_time_window,
                schedule_expression_timezone,
                start_date,
                end_date,
                group_name,
                schedule_key,
            )

    def _register_at_schedule(
        self,
        context: RequestContext,
        name: Name,
        schedule_expression: ScheduleExpression,
        target: Target,
        flexible_time_window: FlexibleTimeWindow,
        schedule_expression_timezone: Optional[str],
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        action_after_completion: Optional[ActionAfterCompletion],
        group_name: Optional[ScheduleGroupName],
        schedule_key: str,
    ):
        """Register a one-time 'at' schedule."""
        # Parse the datetime from the "at" expression: at(YYYY-MM-DDTHH:MM:SS)
        match = RULE_SCHEDULE_AT_REGEX.match(schedule_expression)
        if not match:
            return

        # Extract the datetime string
        dt_str = schedule_expression[3:-1]  # Remove "at(" and ")"
        
        # Parse the datetime (it's in the specified timezone or UTC)
        tz = ZoneInfo(schedule_expression_timezone) if schedule_expression_timezone else dt_timezone.utc
        schedule_time = datetime.fromisoformat(dt_str).replace(tzinfo=tz)
        
        # Convert to UTC for comparison
        schedule_time_utc = schedule_time.astimezone(dt_timezone.utc)
        now_utc = datetime.now(dt_timezone.utc)
        
        # Check if schedule is in the future
        if schedule_time_utc <= now_utc:
            LOG.debug(f"Schedule {name} time has already passed, skipping execution")
            return
        
        # Check start_date and end_date constraints
        if start_date and schedule_time_utc < start_date.replace(tzinfo=dt_timezone.utc):
            LOG.debug(f"Schedule {name} before start date, skipping")
            return
        if end_date and schedule_time_utc > end_date.replace(tzinfo=dt_timezone.utc):
            LOG.debug(f"Schedule {name} after end date, skipping")
            return
        
        # Calculate delay in seconds
        delay_seconds = (schedule_time_utc - now_utc).total_seconds()
        
        # Apply flexible time window if configured
        if flexible_time_window.get("Mode") == FlexibleTimeWindowMode.FLEXIBLE:
            max_window = flexible_time_window.get("MaximumWindowInMinutes", 0)
            if max_window > 0:
                # Add random delay within the window
                additional_delay = random.uniform(0, max_window * 60)
                delay_seconds += additional_delay
        
        # Create execution function
        def execute_schedule():
            time.sleep(delay_seconds)
            try:
                self._execute_schedule(context, name, target, group_name)
                
                # Handle action after completion
                if action_after_completion == ActionAfterCompletion.DELETE:
                    LOG.debug(f"Auto-deleting schedule {name} after execution")
                    try:
                        backend = scheduler_backends[context.account_id][context.region]
                        backend.delete_schedule(name=name, group_name=group_name or "default")
                    except Exception as e:
                        LOG.warning(f"Failed to auto-delete schedule {name}: {e}")
            except Exception as e:
                LOG.error(f"Failed to execute schedule {name}: {e}")
            finally:
                # Cleanup thread reference
                if schedule_key in self._at_schedule_threads:
                    del self._at_schedule_threads[schedule_key]
        
        # Start the thread
        thread = FuncThread(execute_schedule, name=f"scheduler-at-{name}")
        thread.start()
        self._at_schedule_threads[schedule_key] = thread
        
        LOG.debug(f"Registered one-time schedule {name} to execute in {delay_seconds} seconds")

    def _register_recurring_schedule(
        self,
        context: RequestContext,
        name: Name,
        schedule_expression: ScheduleExpression,
        target: Target,
        flexible_time_window: FlexibleTimeWindow,
        schedule_expression_timezone: Optional[str],
        start_date: Optional[datetime],
        end_date: Optional[datetime],
        group_name: Optional[ScheduleGroupName],
        schedule_key: str,
    ):
        """Register a recurring schedule (cron or rate)."""
        store = self.get_store(context)
        
        try:
            # Convert to cron expression
            cron = convert_schedule_to_cron(schedule_expression)
        except ValueError as e:
            LOG.error(f"Error parsing schedule expression: {e}")
            raise ValidationException("Parameter ScheduleExpression is not valid.") from e
        
        # Create execution function
        def execute_func():
            # Check if schedule should run based on start/end dates
            now_utc = datetime.now(dt_timezone.utc)
            if start_date and now_utc < start_date.replace(tzinfo=dt_timezone.utc):
                return
            if end_date and now_utc > end_date.replace(tzinfo=dt_timezone.utc):
                return
            
            # Apply flexible time window if configured
            if flexible_time_window.get("Mode") == FlexibleTimeWindowMode.FLEXIBLE:
                max_window = flexible_time_window.get("MaximumWindowInMinutes", 0)
                if max_window > 0:
                    delay = random.uniform(0, max_window * 60)
                    time.sleep(delay)
            
            self._execute_schedule(context, name, target, group_name)
        
        LOG.debug(f"Adding recurring schedule {name} with cron: {cron}")
        job_id = JobScheduler.instance().add_job(execute_func, cron, enabled=True)
        store.scheduled_jobs[schedule_key] = job_id

    def _cancel_schedule(
        self, context: RequestContext, name: Name, group_name: Optional[ScheduleGroupName]
    ):
        """Cancel a scheduled job."""
        store = self.get_store(context)
        schedule_key = self._get_schedule_key(name, group_name)
        
        # Cancel recurring schedule if it exists
        if schedule_key in store.scheduled_jobs:
            job_id = store.scheduled_jobs[schedule_key]
            LOG.debug(f"Cancelling recurring schedule {name} with job_id {job_id}")
            JobScheduler.instance().cancel_job(job_id)
            del store.scheduled_jobs[schedule_key]
        
        # Cancel one-time "at" schedule if it exists
        if schedule_key in self._at_schedule_threads:
            LOG.debug(f"Cancelling one-time schedule {name}")
            # Note: We can't forcefully stop the thread, but it will check if schedule still exists
            del self._at_schedule_threads[schedule_key]

    def _execute_schedule(
        self,
        context: RequestContext,
        name: Name,
        target: Target,
        group_name: Optional[ScheduleGroupName],
    ):
        """Execute a schedule by invoking its target."""
        LOG.debug(f"Executing schedule {name}")
        
        # Get schedule details from moto backend
        backend = scheduler_backends[context.account_id][context.region]
        try:
            schedule = backend.get_schedule(name=name, group_name=group_name or "default")
        except Exception as e:
            LOG.warning(f"Schedule {name} not found, may have been deleted: {e}")
            return
        
        # Build schedule ARN for tracing
        schedule_arn = f"arn:aws:scheduler:{context.region}:{context.account_id}:schedule/{group_name or 'default'}/{name}"
        
        # Create event to send to target
        event = {
            "version": "0",
            "id": long_uid(),
            "detail-type": "Scheduled Event",
            "source": "aws.scheduler",
            "account": context.account_id,
            "time": timestamp(format=TIMESTAMP_FORMAT_TZ),
            "region": context.region,
            "resources": [schedule_arn],
            "detail": {},
        }
        
        # If target has custom Input, use that instead
        if target.get("Input"):
            try:
                event = json.loads(target["Input"])
            except json.JSONDecodeError:
                LOG.warning(f"Failed to parse Input for schedule {name}, using default event")
        
        # Create target sender and send event
        try:
            # Create a pseudo-Target dict compatible with TargetSender
            # Scheduler Target format is slightly different from Events Target
            events_target = {
                "Arn": target["Arn"],
                "Id": "1",  # Scheduler doesn't use target IDs
                "RoleArn": target.get("RoleArn"),
                "Input": target.get("Input"),
                "RetryPolicy": target.get("RetryPolicy"),
                "DeadLetterConfig": target.get("DeadLetterConfig"),
            }
            
            # Add service-specific parameters if present
            if "SqsParameters" in target:
                events_target["SqsParameters"] = target["SqsParameters"]
            if "KinesisParameters" in target:
                events_target["KinesisParameters"] = target["KinesisParameters"]
            if "EcsParameters" in target:
                events_target["EcsParameters"] = target["EcsParameters"]
            if "EventBridgeParameters" in target:
                events_target["EventBridgeParameters"] = target["EventBridgeParameters"]
            if "SageMakerPipelineParameters" in target:
                events_target["SageMakerPipelineParameters"] = target["SageMakerPipelineParameters"]
            
            factory = TargetSenderFactory(
                target=events_target,
                rule_arn=schedule_arn,
                rule_name=name,
                region=context.region,
                account_id=context.account_id,
            )
            target_sender = factory.get_target_sender()
            
            # Create trace header for X-Ray
            trace_header = TraceHeader(
                root=long_uid(),
                parent=long_uid(),
                sampled=1,
            )
            
            # Send event to target
            target_sender.process_event(event, trace_header)
            LOG.debug(f"Successfully executed schedule {name} and sent event to target {target['Arn']}")
            
        except Exception as e:
            LOG.error(f"Failed to execute schedule {name} target {target.get('Arn')}: {e}")
            # TODO: Implement retry logic based on RetryPolicy
            # TODO: Send to DLQ if configured

    @staticmethod
    def _get_schedule_key(name: Name, group_name: Optional[ScheduleGroupName]) -> str:
        """Generate a unique key for a schedule."""
        return f"{group_name or 'default'}/{name}"


def _validate_schedule_expression(schedule_expression: str) -> None:
    """Validate schedule expression format."""
    if not (
        RULE_SCHEDULE_CRON_REGEX.match(schedule_expression)
        or RULE_SCHEDULE_RATE_REGEX.match(schedule_expression)
        or RULE_SCHEDULE_AT_REGEX.match(schedule_expression)
    ):
        raise ValidationException(f"Invalid Schedule Expression {schedule_expression}.")


# Keep the patch for backward compatibility
from localstack.utils.patch import patch


@patch(EventBridgeSchedulerBackend.create_schedule)
def create_schedule_patch(fn, self, **kwargs):
    """Patch moto's create_schedule to validate schedule expression."""
    if schedule_expression := kwargs.get("schedule_expression"):
        _validate_schedule_expression(schedule_expression)
    return fn(self, **kwargs)
