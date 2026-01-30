# Building and Deploying LocalStack

This guide explains how to build and deploy this version of LocalStack to your global system.

> **⚠️ FORK NOTICE:** This is a development fork of LocalStack focused on CloudFormation v2. When installed with the recommended method, it will display warnings to prevent accidental production use.
>
> **⚠️ LICENSE COMPLIANCE:** This fork bypasses license checks for development only. See [LICENSE_BYPASS_WARNING.md](LICENSE_BYPASS_WARNING.md) and [LICENSE_COMPLIANCE.md](LICENSE_COMPLIANCE.md) for legal implications.
>
> **🔒 SAFETY BY DEFAULT:** License bypass mechanisms are **EXCLUDED** from default builds and distributions. See [BYPASS_OPT_IN.md](BYPASS_OPT_IN.md) for opt-in configuration.

## Prerequisites

- Python 3.9 or higher
- Docker (for containerized deployments)
- Git

## Installation Options

### Option 1: Install Fork (Recommended for This Fork)

This fork includes a helper script that installs LocalStack with the correct version identifier to show fork warnings:

```bash
# Install the fork with proper version identification
./install-fork.sh
```

This script will:

- Create/activate the virtual environment
- Install LocalStack in editable mode with version `4.9.0+fork.cfnv2.dev`
- Display a production warning when you run `localstack --version` or `localstack start`

**Use this when:** You're working with this fork and want to ensure the fork warnings display correctly.

### Option 2: Install Directly in Development Mode

For manual installation in editable mode:

```bash
# Activate your virtual environment
source .venv/bin/activate

# Install with custom fork version
SETUPTOOLS_SCM_PRETEND_VERSION="4.9.0+fork.cfnv2.dev" pip install -e .

# Or without fork version (will use auto-generated version)
pip install -e .
```

**Use this when:** You want more control over the installation process.

### Option 3: Build and Install Distribution Package

To create a proper distribution package and install it:

```bash
# 1. Create a virtual environment (if you haven't already)
python3 -m venv .venv
source .venv/bin/activate

# 2. Install build dependencies
pip install --upgrade pip setuptools wheel plux

# 3. Build the entry points (REQUIRED!)
make entrypoints

# 4. Build the distribution package
make dist
```

This creates:

- `dist/localstack-core-<version>.tar.gz` (source distribution)
- `dist/localstack_core-<version>-py3-none-any.whl` (wheel distribution)

```bash
# 5. Install globally (deactivate venv first if you want system-wide)
deactivate
pip3 install dist/localstack_core-*.whl
```

**Use this when:** You want to create a proper release package or install a specific version.

### Option 4: Using the Makefile

```bash
# Install all dev dependencies in a virtual environment
make install

# This will:
# - Create a virtual environment (.venv)
# - Install all dependencies
# - Install LocalStack in editable mode
# - Build entry points

# Then activate the venv
source .venv/bin/activate

# Now you can run localstack
localstack start
```

**Use this when:** You're setting up the development environment for the first time.

## Verification Steps

After installation, verify it's working:

```bash
# Check LocalStack CLI is available
localstack --version

# Check which localstack binary is being used
which localstack

# Start LocalStack
localstack start -d

# Check status
localstack status services

# View logs
localstack logs

# Stop LocalStack
localstack stop
```

## For CloudFormation v2 Development

If you're working on the CloudFormation v2 branch, use the development helper scripts:

```bash
# Install in development mode
make install

# Start LocalStack with CloudFormation enabled
./start-dev-cfn.sh

# In another terminal, test CloudFormation availability
./test-cfn-available.sh
```

See [DEV_SETUP.md](DEV_SETUP.md) for more details on CloudFormation v2 development.

## Installing Specific Dependency Sets

The project supports different dependency sets for different use cases:

```bash
# Basic CLI only
make install-basic

# Runtime dependencies (for running services)
make install-runtime

# Test dependencies
make install-test

# Full development environment
make install-dev

# Development with type hints
make install-dev-types

# S3-only runtime
make install-s3
```

## Bypass Inclusion (Opt-In Only)

**By default, license bypass mechanisms are EXCLUDED from all builds.**

### Safe Build (Default - No Bypass)

```bash
# Standard safe build - bypass excluded
make dist

# Verify no bypass in distribution
tar -tzf dist/localstack-core-*.tar.gz | grep bypass
# Should return nothing
```

This is the **recommended** method for any build that might be distributed or deployed beyond local development.

### Development Build (With Bypass)

Only if you need to distribute to other developers for testing:

```bash
# Requires explicit confirmation
make dist-dev
# You will be prompted to type 'dev-only'
```

**⚠️ WARNING**: Development builds:

- Include license bypass mechanisms
- Must NEVER be used in production
- Must NEVER be published to package repositories
- Are for development/testing only

### Controlling Bypass Inclusion

```bash
# Enable bypass for current session
make enable-bypass
source .dev-bypass/enable-bypass.sh

# Disable bypass
make disable-bypass
```

See [BYPASS_OPT_IN.md](BYPASS_OPT_IN.md) for complete configuration documentation.

## Building Docker Image

### Standard Build (Safe - No Bypass)

To build the standard LocalStack Docker image:

```bash
# Build for your platform
make docker-build

# Or specify platform
PLATFORM=amd64 make docker-build
PLATFORM=arm64 make docker-build

# Build with custom image name
IMAGE_NAME=my-localstack-image make docker-build
```

### Development Build (With Bypass)

To build a development Docker image that includes license bypass for testing:

```bash
# Build development image with bypass enabled
make docker-build-dev

# Or specify platform
PLATFORM=amd64 make docker-build-dev
PLATFORM=arm64 make docker-build-dev

# Build with custom image name
DEV_IMAGE_NAME=my-localstack-dev make docker-build-dev
```

**Default image name:** `localstack/localstack-dev:latest`

**⚠️ WARNING**: Development Docker images:

- Include license bypass mechanisms
- Have services pre-enabled (cloudformation, s3, sqs, sns, lambda, etc.)
- Have debug logging enabled by default
- Must NEVER be used in production
- Must NEVER be pushed to public registries
- Are for development/testing only

**Environment variables set in dev image:**

```bash
SERVICES=cloudformation,s3,sqs,sns,lambda,dynamodb,iam,sts,ec2,logs,events,stepfunctions,apigateway,secretsmanager,ssm,kms
STRICT_SERVICE_LOADING=0
DEBUG=1
LOG_LEVEL=debug
LOCALSTACK_DEV_BUILD=1
LOCALSTACK_FORK=dkujawski
```

### Running the Development Docker Image

```bash
# Run the development image
docker run -d -p 4566:4566 -p 4510-4559:4510-4559 \
  -v /var/run/docker.sock:/var/run/docker.sock \
  localstack/localstack-dev:latest

# Or with docker-compose (create docker-compose.dev.yml)
docker-compose -f docker-compose.dev.yml up
```

## Publishing to PyPI

To publish the package to PyPI (requires credentials):

```bash
# Clean previous builds
make clean-dist

# Build and publish
make publish
```

This will:

1. Build the distribution packages
2. Verify entry points are correctly generated
3. Upload to PyPI using twine

## Important Notes

### Package Name

The package is called `localstack-core`, not just `localstack`.

### Entry Points

The `make entrypoints` step is **critical** - it generates the plugin system entry points that LocalStack uses to discover services and extensions. Without this step, LocalStack will not work correctly.

### Virtual Environment

It's recommended to use a virtual environment to avoid conflicts with system packages:

```bash
# Create venv
python3 -m venv .venv

# Activate (macOS/Linux)
source .venv/bin/activate

# Activate (Windows)
.venv\Scripts\activate
```

### Docker vs Native

Most users run LocalStack in Docker containers, but installing natively is useful for:

- Development and debugging
- Integration with IDEs
- Custom modifications
- Performance testing

## Uninstalling

To remove the installed version:

```bash
pip3 uninstall localstack-core
```

To completely clean the development environment:

```bash
make clean
```

This removes:

- Virtual environment
- Build artifacts
- Distribution packages
- Egg info directories

## Troubleshooting

### Import Errors

If you see import errors after installation:

1. Ensure entry points were generated: `make entrypoints`
2. Check that `localstack-core/localstack_core.egg-info/entry_points.txt` exists and is non-empty
3. Reinstall: `pip install -e .`

### Command Not Found

If `localstack` command is not found:

1. Check your PATH includes the Python scripts directory
2. Use the full path: `python -m localstack.cli.main`
3. Ensure the package is actually installed: `pip list | grep localstack`

### Permission Errors

Never use `sudo` or run as root. LocalStack must be installed and run under a local non-root user.

For macOS High Sierra permission issues:

```bash
pip install --user localstack-core
```

## Development Workflow

Recommended workflow for development:

1. **Initial Setup**

   ```bash
   make install
   source .venv/bin/activate
   ```

2. **Make Code Changes**

   - Edit files in `localstack-core/localstack/`

3. **Test Changes**

   ```bash
   # For CloudFormation changes
   ./start-dev-cfn.sh
   
   # For other services
   localstack start
   ```

4. **Run Tests**

   ```bash
   make test
   # Or specific tests
   pytest tests/path/to/test_file.py
   ```

5. **Check Code Quality**

   ```bash
   make lint
   make format
   ```

## Additional Resources

- [README.md](README.md) - General project information
- [DEV_SETUP.md](DEV_SETUP.md) - CloudFormation v2 development setup
- [QUICK_START_DEV.md](QUICK_START_DEV.md) - Quick start guide
- [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) - Contributing guidelines
- [docs/development-environment-setup/](docs/development-environment-setup/) - Detailed setup guide
- [Official Documentation](https://docs.localstack.cloud)
