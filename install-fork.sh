#!/bin/bash
#
# Helper script to install this LocalStack fork with the custom version identifier
# This ensures the fork warning displays correctly in the CLI
#
# ⚠️  WARNING: This fork bypasses LocalStack license checks!
#     - FOR DEVELOPMENT USE ONLY
#     - NOT FOR PRODUCTION
#     - See LICENSE_BYPASS_WARNING.md for legal implications
#

set -e

echo "=========================================="
echo "Installing LocalStack Fork"
echo "=========================================="
echo ""
echo "⚠️  LICENSE NOTICE:"
echo "   This fork includes license bypass mechanisms"
echo "   for development purposes only."
echo ""
echo "   Read LICENSE_BYPASS_WARNING.md before using!"
echo ""
echo "Important Files:"
echo "   - LICENSE_BYPASS_WARNING.md (Quick warning)"
echo "   - LICENSE_COMPLIANCE.md (Full legal guide)"
echo "   - BYPASS_OPT_IN.md (Configuration guide)"
echo ""

# Fork version identifier
FORK_VERSION="4.9.1+fork.cfnv2.dev"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "Virtual environment not found. Creating one..."
    make venv
fi

# Activate virtual environment
source .venv/bin/activate

# Check for localstack-ext and uninstall if present (causes version conflicts with fork)
if pip show localstack-ext > /dev/null 2>&1; then
    echo "⚠️  Found localstack-ext installed"
    echo "   Uninstalling to avoid version conflicts with fork..."
    pip uninstall -y localstack-ext || true
    echo ""
fi

echo "Installing LocalStack fork with version: $FORK_VERSION"
echo "   (including runtime dependencies for --host mode)"
echo ""

# Install with custom version and runtime extras (includes rolo and other runtime deps)
SETUPTOOLS_SCM_PRETEND_VERSION="$FORK_VERSION" pip install -e ".[runtime]"

echo ""
echo "=========================================="
echo "Installation complete!"
echo "=========================================="
echo ""
echo "Verifying installation:"
python -c "from localstack.version import __version__; print(f'  Version: {__version__}')"
echo ""
echo "Note: localstack-ext was uninstalled (if present) to avoid version conflicts."
echo "      The fork version is incompatible with published localstack-ext packages."
echo ""
echo "To start LocalStack for CloudFormation development:"
echo "  ./start-dev-cfn.sh"
echo ""
echo "Or start LocalStack normally:"
echo "  source .venv/bin/activate"
echo "  localstack start"
echo ""

