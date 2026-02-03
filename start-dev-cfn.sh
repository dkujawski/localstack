#!/bin/bash
#
# Helper script to start LocalStack for CloudFormation v2 development
# This bypasses licensing checks to enable testing of CloudFormation changes
#
# ⚠️  WARNING: This script bypasses LocalStack license checks!
#     - FOR DEVELOPMENT USE ONLY
#     - NOT FOR PRODUCTION
#     - See LICENSE_BYPASS_WARNING.md for legal implications
#

set -e

echo "=========================================="
echo "Starting LocalStack for CFN v2 Development"
echo "=========================================="
echo ""
echo "⚠️  LICENSE BYPASS WARNING:"
echo "   This configuration disables license checks"
echo "   FOR DEVELOPMENT USE ONLY"
echo "   See LICENSE_BYPASS_WARNING.md for details"
echo ""

# Set environment variables to enable CloudFormation without license checks
export SERVICES=cloudformation
export STRICT_SERVICE_LOADING=0
export DEBUG=1
export LOG_LEVEL=debug
export DISABLE_EVENTS=1

# Enable CloudFormation v2 if needed (based on your branch work)
# Uncomment if you need to explicitly enable v2 engine
# export PROVIDER_OVERRIDE_CLOUDFORMATION=v2

echo "Configuration:"
echo "  SERVICES=$SERVICES"
echo "  STRICT_SERVICE_LOADING=$STRICT_SERVICE_LOADING"
echo "  DEBUG=$DEBUG"
echo "  LOG_LEVEL=$LOG_LEVEL"
echo "  DISABLE_EVENTS=$DISABLE_EVENTS"
echo ""

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found. Creating one..."
    make venv
fi

# Activate virtual environment
source .venv/bin/activate

# Install dev dependencies if needed
if ! python -c "import localstack" 2>/dev/null; then
    echo "Installing LocalStack dependencies..."
    make install-dev
fi

# Ensure entry points are created (required for plugin system)
if [ ! -s "localstack-core/localstack_core.egg-info/entry_points.txt" ]; then
    echo "Creating entry points..."
    make entrypoints
fi

echo ""
echo "Starting LocalStack..."
echo "Press Ctrl+C to stop"
echo ""

# Start LocalStack
exec bin/localstack start --host

