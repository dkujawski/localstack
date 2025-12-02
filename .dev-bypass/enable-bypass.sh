#!/bin/bash
#
# Enable LocalStack license bypass for current shell session
#
# ⚠️  WARNING: This script bypasses LocalStack license checks!
#     - FOR DEVELOPMENT USE ONLY
#     - NOT FOR PRODUCTION
#     - See ../LICENSE_BYPASS_WARNING.md for legal implications
#
# Usage:
#   source .dev-bypass/enable-bypass.sh
#   localstack start
#

echo "=============================================="
echo "⚠️  ENABLING LICENSE BYPASS"
echo "=============================================="
echo ""
echo "This configuration bypasses LocalStack license"
echo "checks for DEVELOPMENT USE ONLY."
echo ""
echo "Legal Notice:"
echo "  - See LICENSE_BYPASS_WARNING.md"
echo "  - See LICENSE_COMPLIANCE.md"
echo "  - NOT for production use"
echo ""
echo "=============================================="
echo ""

# Enable CloudFormation service (bypasses license checks)
export SERVICES=cloudformation

# Disable strict service loading
export STRICT_SERVICE_LOADING=0

# Enable debug logging
export DEBUG=1
export LOG_LEVEL=debug

# Optional: Force CloudFormation v2 provider
# export PROVIDER_OVERRIDE_CLOUDFORMATION=v2

echo "Environment variables set:"
echo "  SERVICES=$SERVICES"
echo "  STRICT_SERVICE_LOADING=$STRICT_SERVICE_LOADING"
echo "  DEBUG=$DEBUG"
echo "  LOG_LEVEL=$LOG_LEVEL"
echo ""
echo "You can now start LocalStack:"
echo "  localstack start"
echo ""

