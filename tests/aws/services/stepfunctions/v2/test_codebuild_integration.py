"""
Test for CodeBuild service integration in Step Functions.
This validates the fix for GitHub issue regarding CloudFormation v2 deployment failures.
"""

import json

import pytest

from localstack.testing.pytest import markers
from localstack.utils.strings import short_uid


class TestCodeBuildIntegration:
    """Test CodeBuild service integration with Step Functions"""

    @markers.aws.validated
    def test_codebuild_integration_definition_validation(
        self, aws_client, create_iam_role_for_sfn, create_state_machine, snapshot
    ):
        """Test that state machines with CodeBuild integrations can be created successfully"""
        
        # This test validates that the CodeBuild integration is recognized and doesn't cause
        # deployment failures. The actual execution may fail if CodeBuild project doesn't exist,
        # but the state machine creation should succeed.
        
        definition = {
            "Comment": "Test CodeBuild integration",
            "StartAt": "BuildProject",
            "States": {
                "BuildProject": {
                    "Type": "Task",
                    "Resource": "arn:aws:states:::codebuild:startBuild.sync",
                    "Parameters": {
                        "ProjectName": "test-project"
                    },
                    "End": True
                }
            }
        }

        # Create state machine - this should succeed even though CodeBuild project doesn't exist
        create_result = create_state_machine(
            name=f"codebuild-test-{short_uid()}",
            definition=json.dumps(definition),
            roleArn=create_iam_role_for_sfn(),
        )

        snapshot.match("create-result", create_result)
        
        # Verify the state machine was created
        sm_arn = create_result["stateMachineArn"]
        describe_result = aws_client.stepfunctions.describe_state_machine(
            stateMachineArn=sm_arn
        )
        
        snapshot.match("describe-result", describe_result)
        assert describe_result["status"] == "ACTIVE"

    @markers.aws.validated
    def test_map_state_with_codebuild_integration(
        self, aws_client, create_iam_role_for_sfn, create_state_machine, snapshot
    ):
        """Test Map state containing CodeBuild integration (reproduces GitHub issue scenario)"""
        
        # This reproduces the exact scenario from the GitHub issue:
        # Map state with ItemProcessor containing CodeBuild integration
        
        definition = {
            "Comment": "Test Map state with CodeBuild in ItemProcessor",
            "StartAt": "MapStateTest",
            "States": {
                "MapStateTest": {
                    "Type": "Map",
                    "ItemsPath": "$.items",
                    "ItemSelector": {
                        "payload.$": "$",
                        "value.$": "$$.Map.Item.Value"
                    },
                    "ItemProcessor": {
                        "ProcessorConfig": {
                            "Mode": "INLINE"
                        },
                        "StartAt": "BuildStep",
                        "States": {
                            "BuildStep": {
                                "Type": "Task",
                                "Resource": "arn:aws:states:::codebuild:startBuild.sync",
                                "Parameters": {
                                    "ProjectName.$": "$.value.projectName"
                                },
                                "End": True
                            }
                        }
                    },
                    "End": True
                }
            }
        }

        # This should succeed with the fix
        create_result = create_state_machine(
            name=f"map-codebuild-test-{short_uid()}",
            definition=json.dumps(definition),
            roleArn=create_iam_role_for_sfn(),
        )

        snapshot.match("create-result", create_result)
        
        # Verify the state machine was created with correct definition
        sm_arn = create_result["stateMachineArn"]
        describe_result = aws_client.stepfunctions.describe_state_machine(
            stateMachineArn=sm_arn
        )
        
        snapshot.match("describe-result", describe_result)
        assert describe_result["status"] == "ACTIVE"
        
        # Verify the definition was preserved
        parsed_definition = json.loads(describe_result["definition"])
        assert "MapStateTest" in parsed_definition["States"]
        assert parsed_definition["States"]["MapStateTest"]["Type"] == "Map"
        assert "ItemProcessor" in parsed_definition["States"]["MapStateTest"]

    @markers.aws.validated
    @markers.snapshot.skip_snapshot_verify(paths=["$..SdkHttpMetadata", "$..SdkResponseMetadata"])
    def test_codebuild_startbuildbatch_integration(
        self, aws_client, create_iam_role_for_sfn, create_state_machine, snapshot
    ):
        """Test CodeBuild startBuildBatch integration"""
        
        definition = {
            "Comment": "Test CodeBuild batch build integration",
            "StartAt": "BatchBuild",
            "States": {
                "BatchBuild": {
                    "Type": "Task",
                    "Resource": "arn:aws:states:::codebuild:startBuildBatch.sync",
                    "Parameters": {
                        "ProjectName": "test-batch-project"
                    },
                    "End": True
                }
            }
        }

        create_result = create_state_machine(
            name=f"codebuild-batch-test-{short_uid()}",
            definition=json.dumps(definition),
            roleArn=create_iam_role_for_sfn(),
        )

        snapshot.match("create-result", create_result)
        
        sm_arn = create_result["stateMachineArn"]
        describe_result = aws_client.stepfunctions.describe_state_machine(
            stateMachineArn=sm_arn
        )
        
        snapshot.match("describe-result", describe_result)
        assert describe_result["status"] == "ACTIVE"


class TestCloudFormationStepFunctionsErrorHandling:
    """Test improved error handling in CloudFormation deployments"""

    @markers.aws.validated
    def test_invalid_state_machine_clear_error_message(
        self, aws_client, create_iam_role_for_sfn
    ):
        """Test that invalid state machines produce clear error messages"""
        
        # This definition has an intentional error (missing StartAt)
        invalid_definition = {
            "Comment": "Invalid state machine",
            "States": {
                "TestState": {
                    "Type": "Pass",
                    "End": True
                }
            }
        }

        with pytest.raises(Exception) as exc_info:
            aws_client.stepfunctions.create_state_machine(
                name=f"invalid-test-{short_uid()}",
                definition=json.dumps(invalid_definition),
                roleArn=create_iam_role_for_sfn(),
            )
        
        # With the improved error handling, the error message should be informative
        error_message = str(exc_info.value)
        
        # The error should mention the actual problem, not a generic message
        assert error_message != "No active exception to reraise"
        assert error_message != ""
        # Should contain useful information about what went wrong
        assert len(error_message) > 20

