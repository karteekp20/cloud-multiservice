#!/bin/bash

# Account Verification Flow Test Script
# This script tests the complete account verification flow

set -e

BASE_URL="${BASE_URL:-http://localhost:8001}"
PROVIDER="aws"
AWS_ACCOUNT_NUMBER="123456789012"  # Replace with your test AWS account
ROLE_NAME="OnboardingServiceRole"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${BLUE}============================================${NC}"
echo -e "${BLUE}Account Verification Flow Test${NC}"
echo -e "${BLUE}============================================${NC}\n"

# Step 1: Initiate Onboarding
echo -e "${BLUE}Step 1: Initiating Onboarding${NC}"
echo "POST $BASE_URL/api/v1/onboarding/$PROVIDER/initiate"

INITIATE_RESPONSE=$(curl -s -X POST "$BASE_URL/api/v1/onboarding/$PROVIDER/initiate" \
  -H "Content-Type: application/json" \
  -d "{
    \"account_name\": \"Test AWS Account\",
    \"account_identifier\": \"test-$(date +%s)\",
    \"contact_email\": \"test@example.com\",
    \"aws_account_number\": \"$AWS_ACCOUNT_NUMBER\",
    \"aws_role_name\": \"$ROLE_NAME\"
  }")

echo "Response:"
echo "$INITIATE_RESPONSE" | jq '.'

# Extract important values
ONBOARDING_TOKEN=$(echo "$INITIATE_RESPONSE" | jq -r '.onboarding_token // empty')
EXTERNAL_ID=$(echo "$INITIATE_RESPONSE" | jq -r '.external_id // empty')
CF_URL=$(echo "$INITIATE_RESPONSE" | jq -r '.cloudformation_url // empty')
CF_TEMPLATE=$(echo "$INITIATE_RESPONSE" | jq -r '.cloudformation_template // empty')

if [ -z "$ONBOARDING_TOKEN" ]; then
    echo -e "${RED}ERROR: Failed to get onboarding token${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Onboarding initiated successfully${NC}"
echo "Onboarding Token: $ONBOARDING_TOKEN"
echo "External ID: $EXTERNAL_ID"
echo ""

# Save CloudFormation template
CF_TEMPLATE_FILE="cf_template_$ONBOARDING_TOKEN.json"
echo "$CF_TEMPLATE" > "$CF_TEMPLATE_FILE"
echo -e "${GREEN}CloudFormation template saved to: $CF_TEMPLATE_FILE${NC}\n"

echo -e "${BLUE}Step 2: CloudFormation Setup${NC}"
echo "⚠️  Manual Step Required:"
echo "1. Go to: $CF_URL"
echo "2. Review the template (creates OnboardingServiceRole with ReadOnlyAccess)"
echo "3. Click 'Create Stack'"
echo "4. Wait for stack creation to complete (2-3 minutes)"
echo "5. Go to CloudFormation Outputs and copy the RoleArn value"
echo ""

# For automated testing, we'll skip the actual CloudFormation
# and use a mock role ARN (this would fail in real verification)
read -p "Enter the Role ARN from CloudFormation outputs (or press Enter to skip): " ROLE_ARN

if [ -z "$ROLE_ARN" ]; then
    ROLE_ARN="arn:aws:iam::$AWS_ACCOUNT_NUMBER:role/$ROLE_NAME"
    echo -e "${RED}Using mock role ARN: $ROLE_ARN${NC}"
    echo -e "${RED}(This will fail verification if actual AWS access isn't configured)${NC}\n"
fi

# Step 3: Verify Account
echo -e "${BLUE}Step 3: Verifying Account${NC}"
echo "POST $BASE_URL/api/v1/onboarding/$PROVIDER/verify/$ONBOARDING_TOKEN"

VERIFY_RESPONSE=$(curl -s -X POST "$BASE_URL/api/v1/onboarding/$PROVIDER/verify/$ONBOARDING_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{
    \"aws_role_arn\": \"$ROLE_ARN\",
    \"external_id\": \"$EXTERNAL_ID\"
  }")

echo "Response:"
echo "$VERIFY_RESPONSE" | jq '.'

# Check if verification succeeded
VERIFY_STATUS=$(echo "$VERIFY_RESPONSE" | jq -r '.status // empty')

if [ "$VERIFY_STATUS" = "verified" ]; then
    echo -e "${GREEN}✓ Account verified successfully!${NC}"
    
    # Show discovered resources
    RESOURCES=$(echo "$VERIFY_RESPONSE" | jq '.resources_discovered')
    echo "Discovered Resources:"
    echo "$RESOURCES" | jq '.'
else
    ERROR_MESSAGE=$(echo "$VERIFY_RESPONSE" | jq -r '.detail // .message // empty')
    if [ -z "$ERROR_MESSAGE" ]; then
        ERROR_MESSAGE=$(echo "$VERIFY_RESPONSE" | jq -r '.error // "Unknown error"')
    fi
    echo -e "${RED}✗ Verification failed: $ERROR_MESSAGE${NC}"
fi

echo -e "\n${BLUE}============================================${NC}"
echo -e "${BLUE}Test Complete${NC}"
echo -e "${BLUE}============================================${NC}\n"

# Cleanup
echo "CloudFormation template saved at: $CF_TEMPLATE_FILE"
echo "You can delete this file if no longer needed."
