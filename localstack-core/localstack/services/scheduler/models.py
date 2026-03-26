from typing import Dict

from localstack.services.stores import AccountRegionBundle, BaseStore, LocalAttribute


class SchedulerStore(BaseStore):
    """Store for tracking scheduled jobs per account and region."""

    # Maps schedule names to their corresponding job IDs in the JobScheduler
    scheduled_jobs: Dict[str, str] = LocalAttribute(default=dict)

    # Maps schedule group + name to schedule metadata for quick lookup
    schedule_metadata: Dict[str, dict] = LocalAttribute(default=dict)


scheduler_stores = AccountRegionBundle("scheduler", SchedulerStore)

