# LocalStack GitHub Issue: Step Functions CloudFormation v2 Support for Complex State Machines

## Issue Summary

**Title:** CloudFormation v2 fails to deploy AWS::Serverless::StateMachine with complex Map states and service integrations

**Labels:** `aws:stepfunctions`, `aws:cloudformation:v2`, `type:bug`, `status:triage needed`

## Description

LocalStack's CloudFormation v2 provider fails to deploy `AWS::Serverless::StateMachine` resources containing complex Step Functions features, specifically Map states with ItemProcessor configurations and advanced service integrations. This prevents local development and testing of production-equivalent Step Functions workflows.

## Environment Details

- **LocalStack Version:** 4.8.2.dev27
- **LocalStack Build Date:** 2025-09-25
- **LocalStack Build Git Hash:** 15fc42793
- **Operating System:** macOS 14.6.0 (darwin 23.6.0)
- **Docker Version:** Docker Desktop
- **SAM CLI Version:** 1.x
- **CloudFormation Provider:** v2 (default)

## Error Details

### Primary Error

```
Resource provider operation failed: 'No active exception to reraise'
Execute change set failed: Resource provider operation failed: No active exception to reraise
```

### CloudFormation Logs

```
2025-09-25T18:51:32.118 WARN --- [-functhread5] l.s.c.e.v.change_set_model : Resource provider operation failed: 'No active exception to reraise'
2025-09-25T18:51:32.118 WARN --- [-functhread5] l.s.c.e.v.change_set_model : Resource provider operation failed: 'Resource provider operation failed: No active exception to reraise'
2025-09-25T18:51:32.118 ERROR --- [-functhread5] l.s.c.v2.provider : Execute change set failed: Resource provider operation failed: No active exception to reraise
```

## Problematic State Machine Features

### 1. Map States with ItemProcessor

The following Map state configuration causes deployment failures:

```json
{
  "Type": "Map",
  "ItemsPath": "$.triggerRequestStateMachineObjects",
  "ItemSelector": {
    "payload.$": "$",
    "value.$": "$$.Map.Item.Value"
  },
  "ItemProcessor": {
    "ProcessorConfig": {
      "Mode": "INLINE"
    },
    "StartAt": "ExecuteTerraformECRUpdateDataPlaneStateMachines",
    "States": {
      "ExecuteTerraformECRUpdateDataPlaneStateMachines": {
        "Type": "Task",
        "TimeoutSeconds": 86400,
        "Resource": "arn:aws:states:::states:startExecution.sync",
        "Parameters": {
          "StateMachineArn.$": "$.value.stateMachineArn",
          "Input": {
            "type.$": "$.value.Input.deploymentType",
            "deploymentId.$": "$.payload.deployment.Payload.id"
          }
        }
      }
    }
  }
}
```

### 2. Advanced Service Integrations

These service integrations fail during CloudFormation deployment:

- `arn:aws:states:::states:startExecution.sync` (nested state machine execution)
- `arn:aws:states:::codebuild:startBuild.sync` (CodeBuild integration)
- `arn:aws:states:::lambda:invoke.waitForTaskToken` (async Lambda with task tokens)

### 3. Complex JSONPath Expressions

Advanced JSONPath filtering expressions are not supported:

```json
{
  "ResultSelector": {
    "QueueFailures.$": "$[?(@.deploymentResult.status != 'COMPLETED')]"
  }
}
```

## Steps to Reproduce

### 1. Create Complex State Machine

Create a state machine with the following features:

- Multiple Map states with ItemProcessor configurations
- Nested state machine executions using `startExecution.sync`
- CodeBuild service integrations
- Advanced JSONPath expressions

### 2. Deploy via SAM/CloudFormation

```bash
# Start LocalStack
localstack start -d

# Deploy SAM template containing complex state machine
samlocal deploy \
  --template-file sam-template.yml \
  --stack-name test-stack \
  --capabilities CAPABILITY_IAM
```

### 3. Observe Failure

The deployment fails during CloudFormation change set execution with the error:

```
Resource provider operation failed: 'No active exception to reraise'
```

## Expected Behavior

1. **Successful Deployment:** Complex state machines should deploy successfully via CloudFormation
2. **Feature Support:** All AWS Step Functions features should be supported, including:
   - Map states with ItemProcessor and ProcessorConfig
   - Service integrations (states:startExecution.sync, codebuild:startBuild.sync)
   - Advanced JSONPath expressions and filtering
   - Task token management for async operations

3. **Error Handling:** Clear error messages when unsupported features are encountered

## Actual Behavior

1. **Deployment Failure:** CloudFormation v2 fails to deploy state machines with complex features
2. **Cryptic Errors:** Generic "No active exception to reraise" error provides no actionable information
3. **Silent Failures:** No indication of which specific features are unsupported

## Impact Assessment

### High Impact for Enterprise Applications

This limitation prevents local development and testing of production-grade Step Functions workflows that use:

- Complex orchestration patterns
- Multi-service integrations
- Advanced data processing with Map states
- Enterprise-scale state machine architectures

### Development Workflow Disruption

Teams cannot:

- Test Step Functions locally during development
- Validate complex workflows before AWS deployment
- Use LocalStack for comprehensive integration testing
- Maintain development/production parity

## Workaround Analysis

### Attempted Workarounds

1. **CloudFormation Legacy Provider**

   ```bash
   export PROVIDER_OVERRIDE_CLOUDFORMATION=legacy
   ```

   **Result:** CloudFormation service becomes unavailable with 501 errors

2. **Simplified State Machines**
   - Removing Map states with ItemProcessor
   - Replacing service integrations with simple Lambda calls
   **Result:** Partial success but significant deviation from production logic

3. **Step Functions Provider Override**

   ```bash
   export PROVIDER_OVERRIDE_STEPFUNCTIONS=v2
   ```

   **Result:** No improvement in CloudFormation deployment

### Current Solution

**Hybrid Approach:** Use LocalStack for basic services (Lambda, API Gateway, RDS) and AWS sandbox for Step Functions testing.

## Proposed Solutions

### 1. Enhanced CloudFormation v2 Step Functions Support

- Implement full support for Map states with ItemProcessor
- Add support for all AWS service integrations
- Improve JSONPath expression parsing and evaluation

### 2. Better Error Reporting

- Provide specific error messages for unsupported features
- Include feature compatibility matrix in documentation
- Add validation warnings during template parsing

### 3. Incremental Feature Implementation

- Prioritize most commonly used Step Functions features
- Provide feature flags for experimental support
- Document current limitations and roadmap

## Test Case for Validation

### Minimal Reproduction Case

```yaml
# sam-template-minimal.yml
AWSTemplateFormatVersion: '2010-09-09'
Transform: AWS::Serverless-2016-10-31

Resources:
  TestStateMachine:
    Type: AWS::Serverless::StateMachine
    Properties:
      Name: test-complex-state-machine
      Definition:
        Comment: "Test complex Step Functions features"
        StartAt: "TestMapState"
        States:
          TestMapState:
            Type: Map
            ItemsPath: "$.items"
            ItemSelector:
              payload.$: "$"
              value.$: "$$.Map.Item.Value"
            ItemProcessor:
              ProcessorConfig:
                Mode: "INLINE"
              StartAt: "ProcessItem"
              States:
                ProcessItem:
                  Type: Task
                  Resource: "arn:aws:states:::lambda:invoke"
                  Parameters:
                    FunctionName: "test-function"
                    Payload.$: "$"
                  End: true
            End: true
```

### Expected Outcome

This minimal state machine should deploy successfully and be executable in LocalStack.

## Additional Context

### Production Use Case

Our application uses Step Functions for:

- Multi-stage deployment orchestration
- Complex data processing pipelines
- Service integration workflows
- Error handling and retry logic

### Business Impact

Without local Step Functions testing:

- Increased development cycle time
- Higher AWS costs for testing
- Reduced development velocity
- Risk of production issues

## Related Issues

- [Step Functions API support limitations](https://github.com/localstack/localstack/issues/412)
- [API Gateway integration errors](https://github.com/localstack/localstack/issues/3777)
- CloudFormation v2 provider issues (search for similar reports)

## Suggested Priority

**High Priority** - This affects enterprise adoption of LocalStack for complex serverless applications using Step Functions.

## Community Benefit

Resolving this issue would:

- Enable comprehensive local testing of Step Functions workflows
- Improve LocalStack adoption for enterprise serverless applications
- Reduce dependency on AWS sandbox environments for development
- Support modern serverless architecture patterns

---

**Note:** We are willing to provide additional test cases, logs, or collaborate on testing fixes for this issue. Our team has extensive experience with both Step Functions and LocalStack and can assist with validation of any proposed solutions.
