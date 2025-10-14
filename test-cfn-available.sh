#!/bin/bash
#
# Quick test script to verify CloudFormation is available in LocalStack
#

set -e

echo "Testing CloudFormation availability..."
echo ""

# Wait a moment for LocalStack to be ready
sleep 2

# Test basic CloudFormation operations
echo "1. Testing DescribeStacks..."
aws --endpoint-url=http://localhost:4566 cloudformation describe-stacks --region us-east-1 2>&1 | head -5

echo ""
echo "2. Testing ListStacks..."
aws --endpoint-url=http://localhost:4566 cloudformation list-stacks --region us-east-1 2>&1 | head -5

echo ""
echo "3. Checking service status..."
curl -s http://localhost:4566/_localstack/health | jq '.services.cloudformation // "Service info not available"'

echo ""
echo "=========================================="
echo "If you see valid AWS responses (not 501 errors), CloudFormation is working!"
echo "=========================================="

