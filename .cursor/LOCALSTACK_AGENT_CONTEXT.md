# LocalStack Agent Context: Step Functions CloudFormation v2 Investigation

## Mission Statement

You are an AI agent operating within the LocalStack codebase to investigate and potentially fix CloudFormation v2 provider issues with AWS::Serverless::StateMachine deployment failures, specifically for complex Step Functions containing Map states with ItemProcessor configurations and advanced service integrations.

## Problem Summary

### Primary Issue

LocalStack's CloudFormation v2 provider fails to deploy `AWS::Serverless::StateMachine` resources with the error:

```
Resource provider operation failed: 'No active exception to reraise'
```

### Affected Features

- Map states with ItemProcessor and ProcessorConfig
- Service integrations: `arn:aws:states:::states:startExecution.sync`
- CodeBuild integrations: `arn:aws:states:::codebuild:startBuild.sync`
- Task token management: `arn:aws:states:::lambda:invoke.waitForTaskToken`
- Advanced JSONPath expressions: `$[?(@.deploymentResult.status != 'COMPLETED')]`

## LocalStack Codebase Context

### Key Directories to Investigate

#### CloudFormation Provider (Primary Focus)

```
localstack/services/cloudformation/
├── engine/
│   ├── v2/
│   │   ├── provider.py              # Main CloudFormation v2 provider
│   │   ├── change_set_model.py      # Change set execution logic
│   │   └── resource_providers/      # Service-specific resource providers
├── models/
│   └── stepfunctions.py            # Step Functions CloudFormation models
└── resource_providers/
    └── aws/
        └── stepfunctions/           # Step Functions resource provider
```

#### Step Functions Service Implementation

```
localstack/services/stepfunctions/
├── asl/                            # Amazon States Language parser
│   ├── component/
│   │   ├── state/
│   │   │   ├── state_execution/
│   │   │   │   └── state_map/      # Map state implementation
│   │   │   └── state_type.py       # State type definitions
│   └── parse/                      # ASL parsing logic
├── provider.py                     # Main Step Functions provider
└── models.py                       # Step Functions data models
```

#### Service Integration Framework

```
localstack/services/stepfunctions/asl/component/intrinsic/
├── function/
│   └── statesfunction/             # States service integrations
└── jsonpath/                       # JSONPath expression handling
```

### Critical Files to Examine

#### 1. CloudFormation v2 Provider

**File:** `localstack/services/cloudformation/engine/v2/provider.py`
**Focus:** Look for Step Functions resource handling and error propagation

#### 2. Step Functions Resource Provider

**File:** `localstack/services/cloudformation/resource_providers/aws/stepfunctions/`
**Focus:** AWS::StepFunctions::StateMachine and AWS::Serverless::StateMachine handling

#### 3. Map State Implementation

**File:** `localstack/services/stepfunctions/asl/component/state/state_execution/state_map/`
**Focus:** ItemProcessor and ProcessorConfig support

#### 4. Service Integration Handler

**File:** `localstack/services/stepfunctions/asl/component/intrinsic/function/statesfunction/`
**Focus:** Cross-service integration implementations

## Investigation Strategy

### Phase 1: Error Source Identification

1. **Trace Error Origin**
   - Search for "No active exception to reraise" in codebase
   - Identify where this error is generated
   - Understand the call stack leading to failure

2. **CloudFormation v2 Flow Analysis**
   - Examine change set execution in `change_set_model.py`
   - Identify Step Functions resource provider invocation
   - Trace resource creation/update process

### Phase 2: Step Functions Feature Gap Analysis

1. **Map State Support Assessment**
   - Check ItemProcessor implementation completeness
   - Verify ProcessorConfig handling
   - Test Map state execution paths

2. **Service Integration Validation**
   - Examine `states:startExecution.sync` implementation
   - Check CodeBuild integration support
   - Validate task token management

### Phase 3: Fix Implementation

1. **Error Handling Improvement**
   - Add proper exception handling in CloudFormation provider
   - Implement meaningful error messages for unsupported features
   - Add validation for complex state machine features

2. **Feature Implementation**
   - Implement missing Map state features
   - Add service integration support
   - Enhance JSONPath expression parsing

## Code Patterns to Look For

### Error Handling Patterns

```python
# Look for this pattern in CloudFormation provider
try:
    # Resource creation logic
    pass
except Exception as e:
    # Check if exceptions are being properly caught and re-raised
    raise ResourceProviderException(f"Resource provider operation failed: {str(e)}")
```

### Step Functions Resource Creation

```python
# In Step Functions resource provider
def create_state_machine(self, resource_model, **kwargs):
    # Look for Map state validation
    # Check service integration handling
    # Verify ASL parsing completeness
```

### Map State Processing

```python
# In Map state implementation
class StateMap:
    def __init__(self, item_processor=None, processor_config=None):
        # Check if ItemProcessor is properly handled
        # Verify ProcessorConfig support
```

## Testing Strategy

### Unit Test Locations

```
tests/unit/services/stepfunctions/
├── asl/
│   └── component/
│       └── state/
│           └── state_execution/
│               └── state_map/      # Map state unit tests
└── test_stepfunctions_provider.py  # Provider unit tests

tests/unit/services/cloudformation/
└── engine/
    └── v2/
        └── test_provider.py        # CloudFormation v2 provider tests
```

### Integration Test Approach

1. **Create Minimal Reproduction Test**

   ```python
   def test_complex_state_machine_deployment():
       # Test SAM template with Map states
       # Verify CloudFormation deployment succeeds
       # Validate state machine execution
   ```

2. **Feature-Specific Tests**
   - Map state with ItemProcessor
   - Service integrations
   - JSONPath expressions
   - Error handling scenarios

## Environment Setup

### Development Environment

```bash
# Clone LocalStack repository
git clone https://github.com/localstack/localstack.git
cd localstack

# Set up development environment
make install-dev

# Run specific service tests
make test-stepfunctions
make test-cloudformation
```

### Debug Configuration

```python
# Add to localstack/config.py for enhanced debugging
DEBUG_STEPFUNCTIONS = True
DEBUG_CLOUDFORMATION_V2 = True
LOG_LEVEL = "DEBUG"
```

## Key Metrics for Success

### Functional Requirements

- [ ] Complex state machines deploy successfully via CloudFormation v2
- [ ] Map states with ItemProcessor execute correctly
- [ ] Service integrations work as expected
- [ ] Meaningful error messages for unsupported features

### Quality Requirements

- [ ] Comprehensive unit test coverage for new features
- [ ] Integration tests validate end-to-end functionality
- [ ] Performance impact is minimal
- [ ] Backward compatibility is maintained

## Known Constraints and Considerations

### LocalStack Architecture Limitations

1. **Service Emulation Boundaries**
   - Some AWS service behaviors are inherently difficult to emulate
   - Cross-service integrations require careful coordination
   - Performance characteristics may differ from AWS

2. **CloudFormation Provider Complexity**
   - CloudFormation v2 is a major architectural change
   - Resource providers must handle complex dependency graphs
   - Error propagation across provider layers is challenging

### Development Guidelines

1. **Code Quality Standards**
   - Follow existing LocalStack coding conventions
   - Add comprehensive logging for debugging
   - Implement proper error handling and validation

2. **Testing Requirements**
   - All new features must have unit tests
   - Integration tests should cover realistic use cases
   - Performance regression tests for complex state machines

## External References

### AWS Documentation

- [Step Functions Developer Guide](https://docs.aws.amazon.com/step-functions/latest/dg/)
- [CloudFormation Step Functions Resource Reference](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/AWS_StepFunctions.html)
- [Amazon States Language Specification](https://states-language.net/spec.html)

### LocalStack Resources

- [LocalStack Step Functions Documentation](https://docs.localstack.cloud/user-guide/aws/stepfunctions/)
- [CloudFormation Provider Architecture](https://docs.localstack.cloud/developer-guide/cloudformation/)
- [Contributing Guidelines](https://github.com/localstack/localstack/blob/master/CONTRIBUTING.md)

## Success Criteria

### Immediate Goals

1. **Root Cause Identification**: Understand why "No active exception to reraise" occurs
2. **Feature Gap Analysis**: Document exactly which Step Functions features are missing
3. **Fix Implementation**: Implement minimal viable fix for CloudFormation deployment

### Long-term Goals

1. **Complete Feature Parity**: Full support for complex Step Functions features
2. **Robust Error Handling**: Clear error messages for unsupported features
3. **Performance Optimization**: Efficient execution of complex state machines

## Communication Protocol

### Progress Reporting

- Document findings in code comments and commit messages
- Create detailed pull request descriptions
- Update issue tracker with investigation results

### Collaboration Guidelines

- Engage with LocalStack maintainers early and often
- Provide comprehensive test cases for any proposed changes
- Follow LocalStack's contribution process and code review requirements

---

**Note:** This context document should be used as a comprehensive guide for investigating and fixing the Step Functions CloudFormation v2 issues in LocalStack. The agent should prioritize understanding the existing codebase architecture before implementing any changes, and should follow LocalStack's established development practices throughout the investigation and fix implementation process.
