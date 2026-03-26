from collections.abc import Callable
from typing import Any, Final

from botocore.exceptions import ClientError

from localstack.aws.api.stepfunctions import HistoryEventType, TaskFailedEventDetails
from localstack.services.stepfunctions.asl.component.common.error_name.custom_error_name import (
    CustomErrorName,
)
from localstack.services.stepfunctions.asl.component.common.error_name.failure_event import (
    FailureEvent,
    FailureEventException,
)
from localstack.services.stepfunctions.asl.component.common.error_name.states_error_name import (
    StatesErrorName,
)
from localstack.services.stepfunctions.asl.component.common.error_name.states_error_name_type import (
    StatesErrorNameType,
)
from localstack.services.stepfunctions.asl.component.state.state_execution.state_task.credentials import (
    StateCredentials,
)
from localstack.services.stepfunctions.asl.component.state.state_execution.state_task.service.resource import (
    ResourceCondition,
    ResourceRuntimePart,
)
from localstack.services.stepfunctions.asl.component.state.state_execution.state_task.service.state_task_service_callback import (
    StateTaskServiceCallback,
)
from localstack.services.stepfunctions.asl.eval.environment import Environment
from localstack.services.stepfunctions.asl.eval.event.event_detail import EventDetails
from localstack.services.stepfunctions.asl.utils.boto_client import boto_client_for
from localstack.services.stepfunctions.asl.utils.encoding import to_json_str

_SUPPORTED_INTEGRATION_PATTERNS: Final[set[ResourceCondition]] = {
    ResourceCondition.Sync,
}

_SUPPORTED_API_PARAM_BINDINGS: Final[dict[str, set[str]]] = {
    "startbuild": {
        "ProjectName",
        "SecondarySourcesOverride",
        "SecondarySourcesVersionOverride",
        "SourceVersion",
        "ArtifactsOverride",
        "SecondaryArtifactsOverride",
        "EnvironmentVariablesOverride",
        "SourceTypeOverride",
        "SourceLocationOverride",
        "SourceAuthOverride",
        "GitCloneDepthOverride",
        "GitSubmodulesConfigOverride",
        "BuildspecOverride",
        "InsecureSslOverride",
        "ReportBuildStatusOverride",
        "BuildStatusConfigOverride",
        "EnvironmentTypeOverride",
        "ImageOverride",
        "ComputeTypeOverride",
        "CertificateOverride",
        "CacheOverride",
        "ServiceRoleOverride",
        "PrivilegedModeOverride",
        "TimeoutInMinutesOverride",
        "QueuedTimeoutInMinutesOverride",
        "EncryptionKeyOverride",
        "IdempotencyToken",
        "LogsConfigOverride",
        "RegistryCredentialOverride",
        "ImagePullCredentialsTypeOverride",
        "DebugSessionEnabled",
    },
    "startbuildbatch": {
        "ProjectName",
        "SecondarySourcesOverride",
        "SecondarySourcesVersionOverride",
        "SourceVersion",
        "ArtifactsOverride",
        "SecondaryArtifactsOverride",
        "EnvironmentVariablesOverride",
        "SourceTypeOverride",
        "SourceLocationOverride",
        "SourceAuthOverride",
        "GitCloneDepthOverride",
        "GitSubmodulesConfigOverride",
        "BuildspecOverride",
        "InsecureSslOverride",
        "ReportBuildBatchStatusOverride",
        "EnvironmentTypeOverride",
        "ImageOverride",
        "ComputeTypeOverride",
        "CertificateOverride",
        "CacheOverride",
        "ServiceRoleOverride",
        "BuildTimeoutInMinutesOverride",
        "QueuedTimeoutInMinutesOverride",
        "EncryptionKeyOverride",
        "IdempotencyToken",
        "LogsConfigOverride",
        "RegistryCredentialOverride",
        "ImagePullCredentialsTypeOverride",
        "BuildBatchConfigOverride",
        "DebugSessionEnabled",
    },
}

# CodeBuild build statuses that indicate the build has completed
_CODEBUILD_COMPLETED_STATUS_SET: Final[set[str]] = {
    "SUCCEEDED",
    "FAILED",
    "FAULT",
    "TIMED_OUT",
    "STOPPED",
}

# CodeBuild build statuses that indicate success
_CODEBUILD_SUCCESS_STATUS_SET: Final[set[str]] = {
    "SUCCEEDED",
}


class StateTaskServiceCodeBuild(StateTaskServiceCallback):
    def __init__(self):
        super().__init__(supported_integration_patterns=_SUPPORTED_INTEGRATION_PATTERNS)

    def _get_supported_parameters(self) -> set[str]:
        return _SUPPORTED_API_PARAM_BINDINGS.get(self.resource.api_action.lower())

    def _from_error(self, env: Environment, ex: Exception) -> FailureEvent:
        if isinstance(ex, ClientError):
            error_code = ex.response["Error"]["Code"]
            error_name = f"CodeBuild.{error_code}"
            status_code = ex.response["ResponseMetadata"]["HTTPStatusCode"]
            error_message = ex.response["Error"]["Message"]
            request_id = ex.response["ResponseMetadata"]["RequestId"]
            response_details = "; ".join(
                [
                    "Service: AWSCodeBuild",
                    f"Status Code: {status_code}",
                    f"Error Code: {error_code}",
                    f"Request ID: {request_id}",
                    "Proxy: null",
                ]
            )
            cause = f"{error_message} ({response_details})"
            return FailureEvent(
                env=env,
                error_name=CustomErrorName(error_name),
                event_type=HistoryEventType.TaskFailed,
                event_details=EventDetails(
                    taskFailedEventDetails=TaskFailedEventDetails(
                        error=error_name,
                        cause=cause,
                        resource=self._get_sfn_resource(),
                        resourceType=self._get_sfn_resource_type(),
                    )
                ),
            )
        return super()._from_error(env=env, ex=ex)

    def _build_sync_resolver(
        self,
        env: Environment,
        resource_runtime_part: ResourceRuntimePart,
        normalised_parameters: dict,
        state_credentials: StateCredentials,
    ) -> Callable[[], Any]:
        codebuild_client = boto_client_for(
            service="codebuild",
            region=resource_runtime_part.region,
            state_credentials=state_credentials,
        )
        submission_output: dict = env.stack.pop()

        # Determine if this is a batch build or single build
        build_id = submission_output.get("Build", {}).get("Id") or submission_output.get(
            "BuildBatch", {}
        ).get("Id")
        is_batch = "BuildBatch" in submission_output

        def _sync_resolver() -> dict:
            if is_batch:
                # Handle batch build sync
                response = codebuild_client.batch_get_build_batches(ids=[build_id])
                build_batches = response.get("buildBatches", [])
                if build_batches:
                    build_batch = build_batches[0]
                    build_status = build_batch.get("buildBatchStatus")

                    if build_status in _CODEBUILD_COMPLETED_STATUS_SET:
                        self._normalise_response(
                            response=response, service_action_name="batch_get_build_batches"
                        )
                        if build_status in _CODEBUILD_SUCCESS_STATUS_SET:
                            return build_batch

                        # Build failed, stopped, timed out, or faulted
                        raise FailureEventException(
                            FailureEvent(
                                env=env,
                                error_name=StatesErrorName(
                                    typ=StatesErrorNameType.StatesTaskFailed
                                ),
                                event_type=HistoryEventType.TaskFailed,
                                event_details=EventDetails(
                                    taskFailedEventDetails=TaskFailedEventDetails(
                                        resource=self._get_sfn_resource(),
                                        resourceType=self._get_sfn_resource_type(),
                                        error=StatesErrorNameType.StatesTaskFailed.to_name(),
                                        cause=to_json_str(build_batch),
                                    )
                                ),
                            )
                        )
            else:
                # Handle single build sync
                response = codebuild_client.batch_get_builds(ids=[build_id])
                builds = response.get("builds", [])
                if builds:
                    build = builds[0]
                    build_status = build.get("buildStatus")

                    if build_status in _CODEBUILD_COMPLETED_STATUS_SET:
                        self._normalise_response(
                            response=response, service_action_name="batch_get_builds"
                        )
                        if build_status in _CODEBUILD_SUCCESS_STATUS_SET:
                            return build

                        # Build failed, stopped, timed out, or faulted
                        raise FailureEventException(
                            FailureEvent(
                                env=env,
                                error_name=StatesErrorName(
                                    typ=StatesErrorNameType.StatesTaskFailed
                                ),
                                event_type=HistoryEventType.TaskFailed,
                                event_details=EventDetails(
                                    taskFailedEventDetails=TaskFailedEventDetails(
                                        resource=self._get_sfn_resource(),
                                        resourceType=self._get_sfn_resource_type(),
                                        error=StatesErrorNameType.StatesTaskFailed.to_name(),
                                        cause=to_json_str(build),
                                    )
                                ),
                            )
                        )
            return None

        return _sync_resolver

    def _eval_service_task(
        self,
        env: Environment,
        resource_runtime_part: ResourceRuntimePart,
        normalised_parameters: dict,
        state_credentials: StateCredentials,
    ):
        service_name = self._get_boto_service_name()
        api_action = self._get_boto_service_action()
        codebuild_client = boto_client_for(
            region=resource_runtime_part.region,
            service=service_name,
            state_credentials=state_credentials,
        )
        response = getattr(codebuild_client, api_action)(**normalised_parameters)
        response.pop("ResponseMetadata", None)
        env.stack.append(response)
