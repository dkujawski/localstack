# Development License Bypass Files

⚠️ **WARNING: DEVELOPMENT USE ONLY**

This directory contains files that bypass LocalStack's license validation for development purposes.

## What's In This Directory

- **Environment configurations** with bypass variables
- **Helper scripts** that enable Pro features without licensing
- **Development-specific** documentation

## Important Notes

1. **Not Included in Default Builds**
   - These files are excluded from `make dist` by default
   - Only included when explicitly opted-in via `make dist-dev`

2. **Never Distribute**
   - Do not include these files in production builds
   - Do not commit `.env` files created from these templates
   - Do not share these files with production systems

3. **Legal Compliance**
   - See [LICENSE_BYPASS_WARNING.md](../LICENSE_BYPASS_WARNING.md)
   - See [LICENSE_COMPLIANCE.md](../LICENSE_COMPLIANCE.md)
   - Use only for local development and testing

## Files

### `dev.env.template`

Environment variable template for bypassing license checks.

**Usage:**

```bash
# Copy to root directory
cp .dev-bypass/dev.env.template dev.env

# Start LocalStack with bypass
source dev.env
localstack start
```

### `enable-bypass.sh`

Helper script to enable bypass for current session.

**Usage:**

```bash
source .dev-bypass/enable-bypass.sh
```

## Enabling Bypass for Development

### Quick Start

```bash
# Option 1: Use the setup script
./install-fork.sh

# Option 2: Manual setup
cp .dev-bypass/dev.env.template dev.env
source dev.env
localstack start
```

### For Build Distribution

To create a development build with bypass included:

```bash
# Edit .bypass-config
# Set: INCLUDE_LICENSE_BYPASS=true

# Build development distribution
make dist-dev
```

**⚠️ WARNING:** Development distributions must NOT be used in production!

## Disabling Bypass (Default)

The bypass is disabled by default. Regular builds exclude these files:

```bash
# Standard build (no bypass)
make dist

# This is safe for distribution
```

## Questions?

- **License Questions**: See [LICENSE_COMPLIANCE.md](../LICENSE_COMPLIANCE.md)
- **LocalStack Support**: <info@localstack.cloud>
- **Official Pricing**: <https://localstack.cloud/pricing>
