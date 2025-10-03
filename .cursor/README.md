# PUSH Control Plane Local Testing with LocalStack

## One-Time Setup

Make sure you have the following tools installed. `awslocal` and `samlocal` are thin wrappers for the AWS CLI and AWS SAM CLI that pass all requests to LocalStack instead of the AWS cloud.

- [Docker](https://docs.docker.com/desktop/install/mac-install/)
- [AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- [AWS SAM](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html)
- [LocalStack](https://docs.localstack.cloud/getting-started/installation/)
- [`awslocal` CLI](https://docs.localstack.cloud/user-guide/integrations/aws-cli/#localstack-aws-cli-awslocal)
- [`samlocal` CLI](https://docs.localstack.cloud/user-guide/integrations/aws-sam/#aws-sam-cli-for-localstack)

## Deploying to LocalStack

Running the `npm run localstack` command will

- Build the Lambdas from `src/` to `dist/`
- Start LocalStack in detached mode (if it is not already running)
- Deploy the `localstack/sam-template.yml` SAM template to LocalStack

## Limitations

### Event Bridge Scheduler

Event Bridge Scheduler is not supported by LocalStack. When testing locally the Create Scheduled Event Lambda will invoke the Trigger Request State Machine via the Execute State Machine Lambda rather than using Event Bridge Scheduler

## Lambda Hot Reloading

Run the `npm run build:watch` command to have `ncc` watch the source Lambda files. Use `ctrl + c` to stop the watch script.

Changes are then built and updated in [LocalStack with hot reloading](https://docs.localstack.cloud/user-guide/tools/lambda-tools/hot-reloading/#hot-reloading-for-typescript-lambdas).

**Note:** only Lambdas are hot reloaded. Changes to other resources, such as step function definitions, will need to be deployed again with `npm run localstack`

## API Requests

The API Gateway Endpoint URLs and the Lambda function names will be output from the SAM template. Making requests to the Control Plane [Internal|External] API Gateway endpoint at one of the path events in the SAM template will invoke the Lambda

Example: `curl -X POST -H "Content-Type: application/json" -d '{"slack_id": "AB123C45D", "email": "john.doe@example.com"}' http://localhost:4566/restapis/REST_API_ID_HERE/local/_user_request_/validate-approver`

### Database

You'll need to follow these commands to seed the localstack database:

```
export DB_URL=mysql://root:admin@localhost:3306/PUSHControlPlaneDatabase
npx prisma generate
npx prisma db push
npx prisma db seed
```

Note that the DB_URL above is made up of USER:PASS@HOST:PORT/DBNAME and this information can be found in either the docker GUI inspect tab or the sam-template.yml under:

```
ControlPlaneDatabaseName
ControlPlaneDatabaseHost
ControlPlaneDatabasePort
ControlPlaneDatabaseUserName
ControlPlaneDatabasePassword
```

## Logs
You can access logs by opening Docker Desktop, going to `Container` and clicking on the running container named `localstack_main`.

### Lambda
You can access logs for a specific Lambda with [`awslocal logs tail`](https://awscli.amazonaws.com/v2/documentation/api/latest/reference/logs/tail.html). The name of the log group is `/aws/lambda/LAMBDA_NAME`.

Example: `awslocal logs tail "/aws/lambda/push-api-lambda-localstack"`

### Step Functions

- `sh localstack/get-state-machine-latest-execution.sh [process|trigger]`
  - Prints the logs for the latest execution of the given state machine
- `awslocal stepfunctions list-executions --state-machine-arn STATE_MACHINE_ARN`
  - Get recent execution ARNS
- `awslocal stepfunctions describe-execution --execution-arn EXECUTION_ARN`
  - Describe if the execution passed or failed
- `awslocal stepfunctions get-execution-history --execution-arn EXECUTION_ARN`
  - View detailed info about each step in the execution

## Shutting Down

`localstack stop` will shut down LocalStack, destroying all resources deployed to LocalStack from AWS SAM. Running the `npm run localstack` script again will re-start LocalStack and re-deploy resources. The database will persist when LocalStack is stopped and restarted.
