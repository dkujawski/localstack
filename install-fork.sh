#!/bin/bash
#
# Helper script to install this LocalStack fork with the custom version identifier
# This ensures the fork warning displays correctly in the CLI
#

set -e

echo "=========================================="
echo "Installing LocalStack Fork"
echo "=========================================="
echo ""

# Fork version identifier
FORK_VERSION="4.9.0+fork.cfnv2.dev"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found. Creating one..."
    make venv
fi

# Activate virtual environment
source .venv/bin/activate

echo "Installing LocalStack fork with version: $FORK_VERSION"
echo ""

# Install with custom version
SETUPTOOLS_SCM_PRETEND_VERSION="$FORK_VERSION" pip install -e .

echo ""
echo "=========================================="
echo "Installation complete!"
echo "=========================================="
echo ""
echo "Verifying installation:"
python -c "from localstack.version import __version__; print(f'  Version: {__version__}')"
echo ""
echo "To start LocalStack for CloudFormation development:"
echo "  ./start-dev-cfn.sh"
echo ""
echo "Or start LocalStack normally:"
echo "  source .venv/bin/activate"
echo "  localstack start"
echo ""

