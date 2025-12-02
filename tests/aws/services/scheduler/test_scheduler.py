import json
import time

import pytest
from botocore.exceptions import ClientError

from localstack.testing.aws.util import in_default_partition, is_aws_cloud
from localstack.testing.pytest import markers
from localstack.utils.aws.arns import get_partition
from localstack.utils.common import short_uid


@pytest.mark.skipif(
    not in_default_partition(), reason="Test not applicable in non-default partitions"
)
@markers.aws.validated
def test_list_schedules(aws_client):
    # simple smoke test to assert that the provider is available, without creating any schedules
    result = aws_client.scheduler.list_schedules()
    assert isinstance(result.get("Schedules"), list)


@markers.aws.validated
def test_tag_resource(aws_client, events_scheduler_create_schedule_group, snapshot):
    name = short_uid()
    schedule_group_arn = events_scheduler_create_schedule_group(name)

    response = aws_client.scheduler.tag_resource(
        ResourceArn=schedule_group_arn,
        Tags=[
            {
                "Key": "TagKey",
                "Value": "TagValue",
            }
        ],
    )

    response = aws_client.scheduler.list_tags_for_resource(ResourceArn=schedule_group_arn)

    assert response["Tags"][0]["Key"] == "TagKey"
    assert response["Tags"][0]["Value"] == "TagValue"

    snapshot.match("list-tagged-schedule", response)


@markers.aws.validated
def test_untag_resource(aws_client, events_scheduler_create_schedule_group, snapshot):
    name = short_uid()
    tags = [
        {
            "Key": "TagKey",
            "Value": "TagValue",
        }
    ]
    schedule_group_arn = events_scheduler_create_schedule_group(name, Tags=tags)

    response = aws_client.scheduler.untag_resource(
        ResourceArn=schedule_group_arn, TagKeys=["TagKey"]
    )

    response = aws_client.scheduler.list_tags_for_resource(ResourceArn=schedule_group_arn)

    assert response["Tags"] == []

    snapshot.match("list-untagged-schedule", response)


@markers.aws.validated
@pytest.mark.parametrize(
    "schedule_expression",
    [
        "cron(0 1 * * * *)",
        "cron(7 20 * * NOT *)",
        "cron(INVALID)",
        "cron(0 dummy ? * MON-FRI *)",
        "cron(71 8 1 * ? *)",
        "cron()",
        "rate(10 seconds)",
        "rate(10 years)",
        "rate()",
        "rate(10)",
        "rate(10 minutess)",
        "rate(foo minutes)",
        "rate(-10 minutes)",
        "rate( 10 minutes )",
        " rate(10 minutes)",
        "at(2021-12-31T23:59:59Z)",
        "at(2021-12-31)",
    ],
)
def tests_create_schedule_with_invalid_schedule_expression(
    schedule_expression, aws_client, region_name, account_id, snapshot
):
    rule_name = f"rule-{short_uid()}"

    with pytest.raises(ClientError) as e:
        aws_client.scheduler.create_schedule(
            Name=rule_name,
            ScheduleExpression=schedule_expression,
            FlexibleTimeWindow={
                "MaximumWindowInMinutes": 4,
                "Mode": "FLEXIBLE",
            },
            Target={
                "Arn": f"arn:aws:lambda:{region_name}:{account_id}:function:dummy",
                "RoleArn": f"arn:aws:iam::{account_id}:role/role-name",
            },
        )
    snapshot.match("invalid-schedule-expression", e.value.response)


@markers.aws.validated
def tests_create_schedule_with_valid_schedule_expression(
    create_role, aws_client, region_name, account_id, cleanups, snapshot
):
    role_name = f"test-role-{short_uid()}"
    scheduler_name = f"test-scheduler-{short_uid()}"
    lambda_function_name = f"test-lambda-function-{short_uid()}"
    schedule_expression = "at(2022-12-31T23:59:59)"

    snapshot.add_transformer(snapshot.transform.key_value("ScheduleArn"))

    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "scheduler.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }

    role = aws_client.iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
        Description="IAM Role for EventBridge Scheduler to invoke Lambda.",
    )
    role_arn = role["Role"]["Arn"]

    lambda_arn = f"arn:aws:lambda:{region_name}:{account_id}:function:{lambda_function_name}"
    policy_arn = (
        f"arn:{get_partition(aws_client.iam.meta.region_name)}:iam::aws:policy/AWSLambdaExecute"
    )

    aws_client.iam.attach_role_policy(RoleName=role_name, PolicyArn=policy_arn)

    # Allow some time for IAM role propagation (only needed in AWS)
    if is_aws_cloud():
        time.sleep(10)

    response = aws_client.scheduler.create_schedule(
        Name=scheduler_name,
        ScheduleExpression=schedule_expression,
        FlexibleTimeWindow={
            "MaximumWindowInMinutes": 4,
            "Mode": "FLEXIBLE",
        },
        Target={"Arn": lambda_arn, "RoleArn": role_arn},
    )

    # cleanup
    cleanups.append(
        lambda: aws_client.iam.delete_role_policy(RoleName=role_name, PolicyName=policy_arn)
    )
    cleanups.append(lambda: aws_client.iam.delete_role(RoleName=role_name))
    cleanups.append(lambda: aws_client.scheduler.delete_schedule(Name=scheduler_name))

    snapshot.match("valid-schedule-expression", response)


@markers.aws.needs_fixing
def test_schedule_lambda_execution_rate(
    aws_client, create_lambda_function, create_role, region_name, account_id, cleanups
):
    """Test that a rate-based schedule executes and invokes Lambda."""
    function_name = f"test-function-{short_uid()}"
    role_name = f"test-role-{short_uid()}"
    scheduler_name = f"test-scheduler-{short_uid()}"

    # Create IAM role for scheduler
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "scheduler.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }
    role = aws_client.iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
    )
    role_arn = role["Role"]["Arn"]

    # Attach permissions for Lambda invocation
    aws_client.iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/service-role/AWSLambdaRole",
    )

    # Create Lambda function
    function_arn = create_lambda_function(
        handler_file="echo.handler",
        func_name=function_name,
        runtime="python3.11",
    )["CreateFunctionResponse"]["FunctionArn"]

    # Create schedule with rate expression (every 1 minute)
    aws_client.scheduler.create_schedule(
        Name=scheduler_name,
        ScheduleExpression="rate(1 minute)",
        FlexibleTimeWindow={"Mode": "OFF"},
        Target={"Arn": function_arn, "RoleArn": role_arn},
        State="ENABLED",
    )

    # Wait for schedule to execute (up to 90 seconds)
    max_wait = 90
    start_time = time.time()
    invocation_found = False

    while time.time() - start_time < max_wait:
        # Check CloudWatch Logs for Lambda invocation
        try:
            log_group = f"/aws/lambda/{function_name}"
            streams = aws_client.logs.describe_log_streams(logGroupName=log_group)
            if streams.get("logStreams"):
                invocation_found = True
                break
        except Exception:
            pass
        time.sleep(5)

    # Cleanup
    cleanups.append(lambda: aws_client.scheduler.delete_schedule(Name=scheduler_name))
    cleanups.append(lambda: aws_client.iam.detach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/service-role/AWSLambdaRole",
    ))
    cleanups.append(lambda: aws_client.iam.delete_role(RoleName=role_name))
    cleanups.append(lambda: aws_client.lambda_.delete_function(FunctionName=function_name))

    assert invocation_found, "Lambda function was not invoked by the scheduler"


@markers.aws.needs_fixing
def test_schedule_sqs_execution_cron(
    aws_client, sqs_create_queue, create_role, region_name, account_id, cleanups
):
    """Test that a cron-based schedule executes and sends messages to SQS."""
    queue_name = f"test-queue-{short_uid()}"
    role_name = f"test-role-{short_uid()}"
    scheduler_name = f"test-scheduler-{short_uid()}"

    # Create SQS queue
    queue_url = sqs_create_queue(QueueName=queue_name)
    queue_arn = aws_client.sqs.get_queue_attributes(
        QueueUrl=queue_url, AttributeNames=["QueueArn"]
    )["Attributes"]["QueueArn"]

    # Create IAM role for scheduler
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "scheduler.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }
    role = aws_client.iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
    )
    role_arn = role["Role"]["Arn"]

    # Attach permissions for SQS
    aws_client.iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AmazonSQSFullAccess",
    )

    # Create schedule with cron expression (every minute)
    test_message = {"test": "message", "timestamp": time.time()}
    aws_client.scheduler.create_schedule(
        Name=scheduler_name,
        ScheduleExpression="cron(* * * * ? *)",
        FlexibleTimeWindow={"Mode": "OFF"},
        Target={
            "Arn": queue_arn,
            "RoleArn": role_arn,
            "Input": json.dumps(test_message),
        },
        State="ENABLED",
    )

    # Wait for message to arrive (up to 90 seconds)
    max_wait = 90
    start_time = time.time()
    message_received = False

    while time.time() - start_time < max_wait:
        messages = aws_client.sqs.receive_message(
            QueueUrl=queue_url, MaxNumberOfMessages=1, WaitTimeSeconds=5
        )
        if messages.get("Messages"):
            message_received = True
            body = json.loads(messages["Messages"][0]["Body"])
            assert body.get("test") == "message"
            break
        time.sleep(5)

    # Cleanup
    cleanups.append(lambda: aws_client.scheduler.delete_schedule(Name=scheduler_name))
    cleanups.append(lambda: aws_client.iam.detach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AmazonSQSFullAccess",
    ))
    cleanups.append(lambda: aws_client.iam.delete_role(RoleName=role_name))
    cleanups.append(lambda: aws_client.sqs.delete_queue(QueueUrl=queue_url))

    assert message_received, "SQS message was not received from scheduler"


@markers.aws.needs_fixing
def test_schedule_stepfunctions_execution(
    aws_client, create_role, region_name, account_id, cleanups
):
    """Test that a schedule executes and starts a Step Functions state machine."""
    state_machine_name = f"test-sm-{short_uid()}"
    role_name = f"test-role-{short_uid()}"
    scheduler_name = f"test-scheduler-{short_uid()}"

    # Create IAM role for state machine
    sm_trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "states.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }
    sm_role = aws_client.iam.create_role(
        RoleName=f"{role_name}-sm",
        AssumeRolePolicyDocument=json.dumps(sm_trust_policy),
    )
    sm_role_arn = sm_role["Role"]["Arn"]

    # Create state machine with simple definition
    definition = {
        "Comment": "Test state machine",
        "StartAt": "Pass",
        "States": {"Pass": {"Type": "Pass", "Result": "Done", "End": True}},
    }
    sm_response = aws_client.stepfunctions.create_state_machine(
        name=state_machine_name,
        definition=json.dumps(definition),
        roleArn=sm_role_arn,
    )
    sm_arn = sm_response["stateMachineArn"]

    # Create IAM role for scheduler
    scheduler_trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "scheduler.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }
    scheduler_role = aws_client.iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(scheduler_trust_policy),
    )
    scheduler_role_arn = scheduler_role["Role"]["Arn"]

    # Attach permissions for Step Functions
    aws_client.iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AWSStepFunctionsFullAccess",
    )

    # Create schedule with rate expression
    aws_client.scheduler.create_schedule(
        Name=scheduler_name,
        ScheduleExpression="rate(1 minute)",
        FlexibleTimeWindow={"Mode": "OFF"},
        Target={"Arn": sm_arn, "RoleArn": scheduler_role_arn},
        State="ENABLED",
    )

    # Wait for execution (up to 90 seconds)
    max_wait = 90
    start_time = time.time()
    execution_found = False

    while time.time() - start_time < max_wait:
        executions = aws_client.stepfunctions.list_executions(stateMachineArn=sm_arn)
        if executions.get("executions"):
            execution_found = True
            break
        time.sleep(5)

    # Cleanup
    cleanups.append(lambda: aws_client.scheduler.delete_schedule(Name=scheduler_name))
    cleanups.append(lambda: aws_client.iam.detach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AWSStepFunctionsFullAccess",
    ))
    cleanups.append(lambda: aws_client.iam.delete_role(RoleName=role_name))
    cleanups.append(lambda: aws_client.stepfunctions.delete_state_machine(stateMachineArn=sm_arn))
    cleanups.append(lambda: aws_client.iam.delete_role(RoleName=f"{role_name}-sm"))

    assert execution_found, "Step Functions state machine was not executed by scheduler"


@markers.aws.needs_fixing
def test_schedule_at_expression_with_timezone(
    aws_client, sqs_create_queue, create_role, region_name, account_id, cleanups
):
    """Test that an 'at' expression schedule executes at the correct time with timezone."""
    from datetime import datetime, timedelta
    from zoneinfo import ZoneInfo

    queue_name = f"test-queue-{short_uid()}"
    role_name = f"test-role-{short_uid()}"
    scheduler_name = f"test-scheduler-{short_uid()}"

    # Create SQS queue
    queue_url = sqs_create_queue(QueueName=queue_name)
    queue_arn = aws_client.sqs.get_queue_attributes(
        QueueUrl=queue_url, AttributeNames=["QueueArn"]
    )["Attributes"]["QueueArn"]

    # Create IAM role
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "scheduler.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }
    role = aws_client.iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
    )
    role_arn = role["Role"]["Arn"]

    aws_client.iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AmazonSQSFullAccess",
    )

    # Schedule for 15 seconds from now in America/New_York timezone
    tz = ZoneInfo("America/New_York")
    schedule_time = datetime.now(tz) + timedelta(seconds=15)
    schedule_expression = f"at({schedule_time.strftime('%Y-%m-%dT%H:%M:%S')})"

    # Create one-time schedule
    test_message = {"test": "at-expression", "timestamp": time.time()}
    aws_client.scheduler.create_schedule(
        Name=scheduler_name,
        ScheduleExpression=schedule_expression,
        ScheduleExpressionTimezone="America/New_York",
        FlexibleTimeWindow={"Mode": "OFF"},
        Target={
            "Arn": queue_arn,
            "RoleArn": role_arn,
            "Input": json.dumps(test_message),
        },
        State="ENABLED",
    )

    # Wait for message (should arrive in ~15 seconds, wait up to 30)
    start_time = time.time()
    message_received = False

    while time.time() - start_time < 30:
        messages = aws_client.sqs.receive_message(
            QueueUrl=queue_url, MaxNumberOfMessages=1, WaitTimeSeconds=2
        )
        if messages.get("Messages"):
            message_received = True
            elapsed = time.time() - start_time
            # Verify it executed around the right time (within 5 seconds tolerance)
            assert 10 < elapsed < 25, f"Schedule executed at wrong time: {elapsed}s"
            break

    # Cleanup
    cleanups.append(lambda: aws_client.iam.detach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AmazonSQSFullAccess",
    ))
    cleanups.append(lambda: aws_client.iam.delete_role(RoleName=role_name))
    cleanups.append(lambda: aws_client.sqs.delete_queue(QueueUrl=queue_url))
    # Schedule may have been auto-deleted, so try-catch
    try:
        aws_client.scheduler.delete_schedule(Name=scheduler_name)
    except Exception:
        pass

    assert message_received, "Message was not received from 'at' expression schedule"


@markers.aws.needs_fixing
def test_schedule_auto_delete_after_completion(
    aws_client, sqs_create_queue, create_role, region_name, account_id, cleanups
):
    """Test that schedules are auto-deleted when ActionAfterCompletion is DELETE."""
    from datetime import datetime, timedelta, timezone

    queue_name = f"test-queue-{short_uid()}"
    role_name = f"test-role-{short_uid()}"
    scheduler_name = f"test-scheduler-{short_uid()}"

    # Create SQS queue
    queue_url = sqs_create_queue(QueueName=queue_name)
    queue_arn = aws_client.sqs.get_queue_attributes(
        QueueUrl=queue_url, AttributeNames=["QueueArn"]
    )["Attributes"]["QueueArn"]

    # Create IAM role
    trust_policy = {
        "Version": "2012-10-17",
        "Statement": [
            {
                "Effect": "Allow",
                "Principal": {"Service": "scheduler.amazonaws.com"},
                "Action": "sts:AssumeRole",
            }
        ],
    }
    role = aws_client.iam.create_role(
        RoleName=role_name,
        AssumeRolePolicyDocument=json.dumps(trust_policy),
    )
    role_arn = role["Role"]["Arn"]

    aws_client.iam.attach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AmazonSQSFullAccess",
    )

    # Schedule for 10 seconds from now
    schedule_time = datetime.now(timezone.utc) + timedelta(seconds=10)
    schedule_expression = f"at({schedule_time.strftime('%Y-%m-%dT%H:%M:%S')})"

    # Create schedule with ActionAfterCompletion set to DELETE
    aws_client.scheduler.create_schedule(
        Name=scheduler_name,
        ScheduleExpression=schedule_expression,
        FlexibleTimeWindow={"Mode": "OFF"},
        Target={
            "Arn": queue_arn,
            "RoleArn": role_arn,
            "Input": json.dumps({"test": "auto-delete"}),
        },
        State="ENABLED",
        ActionAfterCompletion="DELETE",
    )

    # Verify schedule exists
    schedule = aws_client.scheduler.get_schedule(Name=scheduler_name)
    assert schedule["Name"] == scheduler_name

    # Wait for execution and auto-deletion (up to 25 seconds)
    time.sleep(20)

    # Verify schedule was deleted
    with pytest.raises(ClientError) as exc:
        aws_client.scheduler.get_schedule(Name=scheduler_name)
    assert exc.value.response["Error"]["Code"] == "ResourceNotFoundException"

    # Cleanup
    cleanups.append(lambda: aws_client.iam.detach_role_policy(
        RoleName=role_name,
        PolicyArn=f"arn:{get_partition(region_name)}:iam::aws:policy/AmazonSQSFullAccess",
    ))
    cleanups.append(lambda: aws_client.iam.delete_role(RoleName=role_name))
    cleanups.append(lambda: aws_client.sqs.delete_queue(QueueUrl=queue_url))
