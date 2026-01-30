# License Bypass Opt-In Configuration

This document explains how the license bypass system works and how to opt-in for development purposes.

## Overview

**By default, license bypass mechanisms are EXCLUDED from all builds and distributions.**

This is a safety measure to ensure:

- ✅ Production builds are compliant
- ✅ Distributions don't contain bypass code
- ✅ Accidental production deployment is prevented
- ✅ Legal compliance is maintained

## Default Behavior (SAFE)

### Standard Build

```bash
# This creates a SAFE distribution without bypass
make dist

# Or standard installation
pip install -e .
```

**What's excluded:**

- `.dev-bypass/` directory and all contents
- `dev.env` files
- Development helper scripts
- Bypass-specific documentation

**What's included:**

- Full LocalStack functionality (Community edition)
- License compliance documentation
- Standard configuration

## Opt-In for Development

To enable bypass mechanisms for development, you have several options:

### Option 1: Use Development Scripts (Recommended)

The easiest way for local development:

```bash
# Use the development installation script
./install-fork.sh

# Or manually enable bypass
make enable-bypass
source .dev-bypass/enable-bypass.sh
localstack start
```

### Option 2: Build Development Distribution

To create a distribution that includes bypass (for development/testing only):

```bash
# This requires explicit confirmation
make dist-dev
```

You will be prompted to type `dev-only` to confirm you understand this is for development use only.

**⚠️ WARNING**: Development distributions must NEVER be:

- Deployed to production
- Distributed to end users
- Used in commercial environments
- Published to package repositories

### Option 3: Build Development Docker Image

To build a Docker image with bypass enabled:

```bash
# Build development Docker image
make docker-build-dev

# Run the development image
docker run -d -p 4566:4566 -p 4510-4559:4510-4559 \
  -v /var/run/docker.sock:/var/run/docker.sock \
  localstack/localstack-dev:latest
```

This creates an image named `localstack/localstack-dev:latest` with:
- Pre-configured environment variables for bypass
- Services enabled by default
- Debug logging enabled

**⚠️ WARNING**: Development Docker images must NEVER be:
- Deployed to production
- Pushed to public registries
- Used in commercial environments

### Option 4: Manual Configuration

For advanced users who want fine-grained control:

```bash
# 1. Copy bypass template
cp .dev-bypass/dev.env.template dev.env

# 2. Edit dev.env to customize bypass settings

# 3. Source the environment
source dev.env

# 4. Install and run
pip install -e .
localstack start
```

## Bypass Configuration System

### Configuration File: `.bypass-config`

This file controls bypass inclusion in builds:

```bash
# Set to "true" to include bypass in builds
INCLUDE_LICENSE_BYPASS=false  # Default: false (safe)
```

### Marker File: `.bypass-enabled`

When bypass is active, a marker file `.bypass-enabled` is created. This:

- Prevents accidental safe builds when bypass is active
- Allows build system to detect bypass state
- Is automatically removed by `make disable-bypass`

**Important**: This file is git-ignored and never committed.

## Safety Mechanisms

The build system includes multiple safety checks:

### 1. Default Exclusion

Bypass files are excluded from distributions by default via `MANIFEST.in`:

```manifest
exclude .dev-bypass/**
exclude dev.env
exclude start-dev-cfn.sh
# ... etc
```

### 2. Build Validation

Safe builds (`make dist`) will fail if bypass is enabled:

```bash
$ make dist
ERROR: Bypass is currently enabled. Cannot create safe distribution.
Run 'make disable-bypass' first or use 'make dist-dev' for development builds.
```

### 3. Publish Protection

Publishing to PyPI includes checks to prevent bypass files:

```bash
$ make publish
ERROR: Distribution contains bypass files! Refusing to publish.
This appears to be a development build. Only safe builds can be published.
```

### 4. Explicit Confirmation

Development builds require typing confirmation:

```bash
$ make dist-dev
⚠️  WARNING: BUILDING DEVELOPMENT DISTRIBUTION
...
Type 'dev-only' to continue: _
```

## Checking Distribution Contents

To verify a distribution doesn't contain bypass files:

```bash
# After building
tar -tzf dist/localstack-core-*.tar.gz | grep -E "bypass|dev\.env"

# Should return nothing (empty output)
# If it shows files, the distribution contains bypass code
```

## Disabling Bypass

To return to safe mode:

```bash
# Method 1: Using Makefile
make disable-bypass

# Method 2: Manual
rm -f .bypass-enabled
unset SERVICES STRICT_SERVICE_LOADING DEBUG LOG_LEVEL
```

## Development Workflow

### Recommended Workflow

```bash
# 1. Clone repository
git clone <repo-url>
cd localstack

# 2. Install for development (bypass included)
./install-fork.sh

# 3. Develop and test with bypass
source .dev-bypass/enable-bypass.sh
localstack start
# ... development work ...

# 4. Before committing changes
make disable-bypass

# 5. Test without bypass (safety check)
pip install -e .
localstack start
# Verify it works without bypass

# 6. If creating distribution
make dist  # Safe build, no bypass
```

### CI/CD Integration

For continuous integration:

```yaml
# Example GitHub Actions
jobs:
  test:
    steps:
      # Install WITHOUT bypass for production tests
      - run: pip install -e .
      
      # Verify no bypass in distribution
      - run: make dist
      - run: |
          if tar -tzf dist/*.tar.gz | grep -q bypass; then
            echo "ERROR: Bypass found in distribution!"
            exit 1
          fi
```

## Files and Directories

### Bypass Files (Not in default distribution)

```
.dev-bypass/                    # All development bypass files
├── README.md                   # Bypass directory documentation
├── dev.env.template            # Environment variable template
├── enable-bypass.sh            # Enable bypass for session
└── start-dev-cfn.sh            # Start with bypass

.bypass-config                  # Configuration file (git-ignored)
.bypass-enabled                 # Marker file (git-ignored)
dev.env                         # Active bypass config (git-ignored)

# Scripts
start-dev-cfn.sh               # Helper script with bypass
install-fork.sh                # Installation script
test-cfn-available.sh          # Testing script

# Documentation
LICENSE_BYPASS_WARNING.md      # Quick warning
DEV_SETUP.md                   # Development setup
QUICK_START_DEV.md             # Quick start guide
```

### Safe Files (Always in distribution)

```
LICENSE.txt                    # Apache License 2.0
LICENSE_COMPLIANCE.md          # Full compliance guide
BUILD_AND_DEPLOY.md            # Build documentation
BYPASS_OPT_IN.md              # This file
README.md                      # Main README
```

## Frequently Asked Questions

### Q: Why is bypass excluded by default?

**A:** To prevent accidental production deployment and ensure legal compliance. You must explicitly opt-in for development use.

### Q: Can I create a distribution with bypass for my team?

**A:** Only if your entire team understands this is for development/testing only, will never reach production, and complies with all legal requirements. See [LICENSE_COMPLIANCE.md](LICENSE_COMPLIANCE.md).

### Q: What if I need bypass in CI/CD?

**A:** For development/testing pipelines, use `make enable-bypass` or source bypass scripts. For production pipelines, use official LocalStack with proper licensing.

### Q: How do I verify my build is safe?

**A:**

1. Check: `tar -tzf dist/*.tar.gz | grep bypass` (should be empty)
2. Run: `make dist` (should succeed without errors)
3. Verify: No `.bypass-enabled` file exists

### Q: Can I disable these safety checks?

**A:** The safety checks are intentional. Disabling them defeats the purpose and increases legal/compliance risk. If you need bypass features, use the proper opt-in mechanisms.

## Legal Compliance

**Remember:**

- Bypass mechanisms are for development ONLY
- See [LICENSE_COMPLIANCE.md](LICENSE_COMPLIANCE.md)
- See [LICENSE_BYPASS_WARNING.md](LICENSE_BYPASS_WARNING.md)
- For production, purchase: <https://localstack.cloud/pricing>

## Support

- **License Questions**: <info@localstack.cloud>
- **Official LocalStack**: <https://github.com/localstack/localstack>
- **Documentation**: <https://docs.localstack.cloud>

---

*Last Updated: October 14, 2025*
