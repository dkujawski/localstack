# Quick Start: CloudFormation Development

> ⚠️ **WARNING**: This bypasses license checks - Development use only! See [LICENSE_BYPASS_WARNING.md](LICENSE_BYPASS_WARNING.md)

## TL;DR

```bash
# Start LocalStack with CloudFormation enabled (bypasses license check)
./start-dev-cfn.sh

# In another terminal, test it's working
./test-cfn-available.sh
```

## What These Scripts Do

### `start-dev-cfn.sh`

Sets `SERVICES=cloudformation` and other dev settings, then starts LocalStack.

### `test-cfn-available.sh`

Quick test to verify CloudFormation is responding (not returning 501 errors).

## Alternative: Docker

```bash
cp dev.env .env
docker-compose up
```

## Verify It's Working

You should see:

- ✅ No "not included in your current license plan" errors
- ✅ CloudFormation API calls return 200 responses
- ✅ Service status shows "available" or "running"

Not this:

- ❌ 501 InternalFailure errors
- ❌ "not included in your current license plan" messages

## What Changed?

Your terminal logs before bypass:

```
INFO --- The API for service 'cloudformation' is either not included in your current license plan...
AWS cloudformation.DescribeStacks => 501 (InternalFailure)
```

Your terminal logs after bypass:

```
INFO --- Starting service: cloudformation
AWS cloudformation.DescribeStacks => 200
```

## More Info

- **Full setup guide**: See `DEV_SETUP.md`
- **Technical details**: See `.cursor/LICENSE_BYPASS_GUIDE.md`
- **Your investigation notes**: See `.cursor/INVESTIGATION_FINDINGS.md`

## Testing Your Changes

1. Make changes to `localstack-core/localstack/services/cloudformation/v2/provider.py`
2. Restart: `./start-dev-cfn.sh`
3. Test: `./test-cfn-available.sh`
4. Or use AWS CLI: `aws --endpoint-url=http://localhost:4566 cloudformation <command>`

## Environment Variables Set

The scripts set:

- `SERVICES=cloudformation` - Enable the service
- `STRICT_SERVICE_LOADING=0` - Don't be strict about what's enabled
- `DEBUG=1` - Show detailed logs
- `LOG_LEVEL=debug` - Debug level logging

That's it! You're ready to test your CloudFormation v2 changes.
