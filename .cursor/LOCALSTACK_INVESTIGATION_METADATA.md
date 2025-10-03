# LocalStack Investigation Metadata

## Technical Investigation Checklist

### 🔍 **Phase 1: Error Source Analysis**

#### CloudFormation v2 Provider Investigation

- [ ] **Search Error Pattern**: Find all occurrences of "No active exception to reraise"

  ```bash
  grep -r "No active exception to reraise" localstack/services/cloudformation/
  ```

- [ ] **Examine Change Set Execution**:
  - File: `localstack/services/cloudformation/engine/v2/change_set_model.py`
  - Look for: Exception handling in resource provider operations
  - Focus: Lines around resource creation/update failures

- [ ] **Resource Provider Chain**: Trace the call stack:

  ```
  CloudFormation v2 Provider → Resource Provider → Step Functions Service
  ```

#### Step Functions Resource Provider Analysis

- [ ] **Locate Step Functions Provider**:
  - Primary: `localstack/services/cloudformation/resource_providers/aws/stepfunctions/`
  - Secondary: `localstack/services/stepfunctions/provider.py`

- [ ] **Check Resource Types**:
  - `AWS::StepFunctions::StateMachine`
  - `AWS::Serverless::StateMachine` (SAM transform)

### 🧩 **Phase 2: Feature Gap Analysis**

#### Map State Implementation Check

- [ ] **Core Map State Files**:

  ```
  localstack/services/stepfunctions/asl/component/state/state_execution/state_map/
  ├── state_map.py                    # Main Map state implementation
  ├── item_processor.py               # ItemProcessor handling
  └── processor_config.py             # ProcessorConfig support
  ```

- [ ] **Validation Points**:
  - ItemProcessor configuration parsing
  - ProcessorConfig mode handling ("INLINE" vs "DISTRIBUTED")
  - ItemSelector and ResultSelector processing

#### Service Integration Assessment

- [ ] **Integration Framework**:

  ```
  localstack/services/stepfunctions/asl/component/intrinsic/function/statesfunction/
  ├── states_function.py              # Base service integration
  ├── start_execution.py              # states:startExecution support
  └── invoke_lambda.py                # lambda:invoke support
  ```

- [ ] **Check Integration Types**:
  - `arn:aws:states:::states:startExecution.sync`
  - `arn:aws:states:::codebuild:startBuild.sync`
  - `arn:aws:states:::lambda:invoke.waitForTaskToken`

#### JSONPath Expression Support

- [ ] **JSONPath Implementation**:

  ```
  localstack/services/stepfunctions/asl/component/intrinsic/jsonpath/
  ├── jsonpath_parser.py              # JSONPath parsing
  └── jsonpath_evaluator.py           # Expression evaluation
  ```

- [ ] **Test Complex Expressions**:
  - Array filtering: `$[?(@.status != 'COMPLETED')]`
  - Nested object access: `$.items[*].config.type`
  - Conditional expressions with operators

### 🔧 **Phase 3: Code Investigation Points**

#### Critical Code Patterns to Search

1. **Exception Handling in CloudFormation Provider**:

   ```python
   # Search for this pattern
   try:
       result = resource_provider.create_resource(...)
   except Exception as e:
       # Look for improper exception handling
       raise Exception("No active exception to reraise")
   ```

2. **Step Functions Resource Creation**:

   ```python
   # In Step Functions resource provider
   def create_state_machine(self, resource_model, **kwargs):
       definition = resource_model.get("Definition")
       # Check if complex ASL parsing fails silently
   ```

3. **Map State Validation**:

   ```python
   # In Map state implementation
   class StateMap:
       def validate_item_processor(self, item_processor):
           # Check if validation is complete
   ```

#### Specific Files to Examine

1. **CloudFormation v2 Provider Entry Point**:
   - File: `localstack/services/cloudformation/engine/v2/provider.py`
   - Method: `execute_change_set()`
   - Look for: Resource provider invocation and error handling

2. **Step Functions CloudFormation Integration**:
   - File: `localstack/services/cloudformation/resource_providers/aws/stepfunctions/stepfunctions_statemachine.py`
   - Methods: `create()`, `update()`, `delete()`
   - Look for: ASL definition processing

3. **ASL Parser Entry Point**:
   - File: `localstack/services/stepfunctions/asl/parse/asl_parser.py`
   - Method: `parse()`
   - Look for: Map state parsing and validation

### 📊 **Debugging Configuration**

#### Environment Variables for Enhanced Logging

```bash
# Set these in LocalStack environment
export DEBUG=1
export LOG_LEVEL=DEBUG
export STEPFUNCTIONS_PROVIDER_V2=1
export CLOUDFORMATION_PROVIDER_V2=1

# Enable specific service debugging
export DEBUG_STEPFUNCTIONS=1
export DEBUG_CLOUDFORMATION=1
```

#### Logging Configuration

```python
# Add to localstack/config.py
import logging

# Enhanced logging for investigation
logging.getLogger('localstack.services.stepfunctions').setLevel(logging.DEBUG)
logging.getLogger('localstack.services.cloudformation.engine.v2').setLevel(logging.DEBUG)
```

### 🧪 **Test Case Development**

#### Minimal Reproduction Cases

1. **Simple Map State Test**:

   ```json
   {
     "Comment": "Minimal Map state test",
     "StartAt": "MapTest",
     "States": {
       "MapTest": {
         "Type": "Map",
         "ItemsPath": "$.items",
         "ItemProcessor": {
           "ProcessorConfig": {"Mode": "INLINE"},
           "StartAt": "ProcessItem",
           "States": {
             "ProcessItem": {"Type": "Pass", "End": true}
           }
         },
         "End": true
       }
     }
   }
   ```

2. **Service Integration Test**:

   ```json
   {
     "Comment": "Service integration test",
     "StartAt": "InvokeStateMachine",
     "States": {
       "InvokeStateMachine": {
         "Type": "Task",
         "Resource": "arn:aws:states:::states:startExecution.sync",
         "Parameters": {
           "StateMachineArn": "arn:aws:states:us-east-1:123456789012:stateMachine:TestSM",
           "Input": {}
         },
         "End": true
       }
     }
   }
   ```

#### CloudFormation Test Templates

1. **Minimal SAM Template**:

   ```yaml
   AWSTemplateFormatVersion: '2010-09-09'
   Transform: AWS::Serverless-2016-10-31
   Resources:
     TestStateMachine:
       Type: AWS::Serverless::StateMachine
       Properties:
         Name: test-complex-features
         Definition: !Ref SimpleMapStateDefinition
   ```

2. **Direct CloudFormation Template**:

   ```yaml
   AWSTemplateFormatVersion: '2010-09-09'
   Resources:
     TestStateMachine:
       Type: AWS::StepFunctions::StateMachine
       Properties:
         StateMachineName: test-direct-cf
         DefinitionString: !Sub |
           ${ComplexMapStateDefinition}
   ```

### 🔍 **Investigation Commands**

#### Code Search Commands

```bash
# Find error source
grep -r "No active exception to reraise" localstack/

# Find Step Functions CloudFormation integration
find localstack/ -name "*.py" -path "*/cloudformation/*" -exec grep -l "stepfunctions\|StateMachine" {} \;

# Find Map state implementation
find localstack/ -name "*.py" -path "*/stepfunctions/*" -exec grep -l "ItemProcessor\|ProcessorConfig" {} \;

# Find service integration handlers
find localstack/ -name "*.py" -path "*/stepfunctions/*" -exec grep -l "startExecution\|codebuild" {} \;
```

#### Git History Analysis

```bash
# Recent changes to CloudFormation v2
git log --oneline --since="6 months ago" -- localstack/services/cloudformation/engine/v2/

# Recent Step Functions changes
git log --oneline --since="6 months ago" -- localstack/services/stepfunctions/

# Search for related issues in commit messages
git log --grep="Map state\|ItemProcessor\|CloudFormation.*StateMachine" --oneline
```

### 📈 **Progress Tracking**

#### Investigation Milestones

- [ ] **Error Source Identified**: Found exact location of "No active exception to reraise"
- [ ] **Call Stack Traced**: Understood complete execution path from CloudFormation to Step Functions
- [ ] **Feature Gaps Documented**: Catalogued missing/incomplete Step Functions features
- [ ] **Root Cause Determined**: Identified why complex state machines fail to deploy
- [ ] **Fix Strategy Defined**: Outlined approach for implementing missing features

#### Implementation Milestones

- [ ] **Error Handling Fixed**: Proper exception propagation in CloudFormation provider
- [ ] **Map State Support**: ItemProcessor and ProcessorConfig implementation
- [ ] **Service Integrations**: Support for states:startExecution.sync and others
- [ ] **JSONPath Enhancement**: Advanced expression parsing and evaluation
- [ ] **Test Coverage**: Comprehensive tests for new features

### 🎯 **Success Validation**

#### Functional Tests

```bash
# Test complex state machine deployment
samlocal deploy --template-file test-complex-sm.yml

# Test Map state execution
awslocal stepfunctions start-execution \
  --state-machine-arn arn:aws:states:us-east-1:000000000000:stateMachine:TestComplexSM \
  --input '{"items": [1, 2, 3]}'

# Test service integration
awslocal stepfunctions start-execution \
  --state-machine-arn arn:aws:states:us-east-1:000000000000:stateMachine:TestServiceIntegration \
  --input '{}'
```

#### Performance Validation

```python
# Performance test for complex state machines
import time
start_time = time.time()
# Execute complex state machine
execution_time = time.time() - start_time
assert execution_time < 10.0  # Should complete within 10 seconds
```

### 📚 **Reference Materials**

#### AWS Specifications

- [Amazon States Language Specification](https://states-language.net/spec.html)
- [Step Functions Service Integrations](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html)
- [Map State Documentation](https://docs.aws.amazon.com/step-functions/latest/dg/amazon-states-language-map-state.html)

#### LocalStack Architecture

- [CloudFormation Provider Architecture](https://docs.localstack.cloud/developer-guide/cloudformation/)
- [Step Functions Implementation Guide](https://docs.localstack.cloud/developer-guide/stepfunctions/)
- [ASL Parser Documentation](https://github.com/localstack/localstack/tree/master/localstack/services/stepfunctions/asl)

#### Related Issues and PRs

- Search GitHub for: `is:issue stepfunctions map state`
- Search GitHub for: `is:pr cloudformation v2 stepfunctions`
- Check LocalStack discussions for Step Functions limitations

---

**Usage Instructions:**

1. Use this checklist systematically to investigate the CloudFormation v2 Step Functions issues
2. Check off items as you complete them to track progress
3. Document findings in code comments and commit messages
4. Update this metadata file with new discoveries and insights
5. Use the test cases to validate fixes before submitting pull requests
