# CloudFormation v2 Development Setup

> ⚠️ **LICENSE COMPLIANCE NOTICE**: This setup bypasses license checks for development purposes only. See [LICENSE_BYPASS_WARNING.md](LICENSE_BYPASS_WARNING.md) and [LICENSE_COMPLIANCE.md](LICENSE_COMPLIANCE.md) for legal implications and proper usage guidelines.

This guide helps you set up LocalStack for CloudFormation v2 development, bypassing license checks for local testing.

## Quick Start

### Option 1: Using the Helper Script (Recommended)

The easiest way to start LocalStack with CloudFormation enabled:

```bash
./start-dev-cfn.sh
```

This script:

- Sets the required environment variables to bypass licensing
- Activates your virtual environment
- Starts LocalStack with CloudFormation enabled
- Enables debug logging for development

### Option 2: Using Docker Compose

If you prefer to run LocalStack in Docker:

```bash
# Copy the dev environment configuration
cp dev.env .env

# Start LocalStack
docker-compose up
```

### Option 3: Manual Setup

If you want to run LocalStack manually with custom configuration:

```bash
# Activate your virtual environment
source .venv/bin/activate

# Set environment variables
export SERVICES=cloudformation
export STRICT_SERVICE_LOADING=0
export DEBUG=1
export LOG_LEVEL=debug

# Start LocalStack
bin/localstack start --host
```

## Testing CloudFormation Availability

After starting LocalStack, verify that CloudFormation is working:

```bash
# In a new terminal window
./test-cfn-available.sh
```

Or manually test:

```bash
# Test DescribeStacks
aws --endpoint-url=http://localhost:4566 cloudformation describe-stacks --region us-east-1

# Check health endpoint
curl http://localhost:4566/_localstack/health | jq '.services.cloudformation'
```

## Understanding the License Bypass

### How It Works

The license check is implemented through a service plugin system:

1. **Service Plugin Manager** checks which services are available based on installed providers
2. **Service Loader** validates if a service exists and is enabled before loading it
3. If either check fails, it raises `NotImplementedError` which gets converted to the license error message

### Environment Variables

- **`SERVICES=cloudformation`**: Explicitly enables CloudFormation service
- **`STRICT_SERVICE_LOADING=0`**: Disables strict checking of service availability
- **`DEBUG=1`**: Enables debug mode for detailed logging
- **`LOG_LEVEL=debug`**: Sets log level to debug for troubleshooting

### Optional: Force v2 Provider

If you need to explicitly force the CloudFormation v2 provider:

```bash
export PROVIDER_OVERRIDE_CLOUDFORMATION=v2
```

## Troubleshooting

### Still Getting "Not Included in License Plan" Error

If you still see the 501 error after setting environment variables:

1. **Check environment variables are set**:

   ```bash
   echo $SERVICES
   echo $STRICT_SERVICE_LOADING
   ```

2. **Restart LocalStack completely** after setting variables

3. **Clear any cached state**:

   ```bash
   rm -rf ./volume/*
   ```

### CloudFormation Not Loading

Check the LocalStack logs for:

- Service loading messages
- Plugin errors
- License check bypasses

Look for lines like:

```
INFO --- Service 'cloudformation' is not enabled
```

### Debugging Your Changes

When testing your CloudFormation v2 provider changes:

1. **Check which provider is active**:

   ```bash
   curl http://localhost:4566/_localstack/plugins | jq '.["localstack.plugins.aws"][] | select(.name | startswith("cloudformation"))'
   ```

2. **Monitor logs** for your specific changes:

   ```bash
   # Look for v2 provider logs
   docker logs localstack-dev-cfn 2>&1 | grep -i "cloudformation"
   ```

3. **Run debug script** to check availability:

   ```python
   python debug_cfn_availability.py
   ```

## Development Workflow

1. **Make changes** to CloudFormation v2 provider code
2. **Restart LocalStack** with `./start-dev-cfn.sh`
3. **Test changes** using AWS CLI or your test scripts
4. **Check logs** for errors or unexpected behavior
5. **Iterate**

## Files Created

- `start-dev-cfn.sh` - Helper script to start LocalStack with CFN enabled
- `test-cfn-available.sh` - Quick test to verify CloudFormation is working
- `dev.env` - Environment configuration for development
- `DEV_SETUP.md` - This documentation file

## Notes

- These configurations are **for development only** and bypass license checks
- Do not commit `.env` file with these settings to production repos
- The license bypass works by setting environment variables that make CloudFormation appear in the list of enabled services
- Your changes to the v2 provider will be active when LocalStack starts with these settings
