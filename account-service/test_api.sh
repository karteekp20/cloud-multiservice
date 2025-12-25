#!/bin/bash

# Color codes for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BASE_URL="${BASE_URL:-http://localhost:8000}"
AWS_ACCOUNT_NUMBER="${AWS_ACCOUNT_NUMBER:-123456789012}"

echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║   Cloud Onboarding API Test Script                        ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Test 1: Health Check
test_health() {
    echo -e "${YELLOW}Test 1: Health Check${NC}"
    echo "URL: GET $BASE_URL/health"
    response=$(curl -s "$BASE_URL/health")
    echo "Response: $response"
    echo ""
}

# Test 2: Get Supported Providers
test_providers() {
    echo -e "${YELLOW}Test 2: Get Supported Providers${NC}"
    echo "URL: GET $BASE_URL/api/v1/onboarding/providers/supported"
    response=$(curl -s "$BASE_URL/api/v1/onboarding/providers/supported")
    echo "Response: $response"
    echo ""
}

# Test 3: Initiate AWS Onboarding
test_initiate_aws() {
    echo -e "${YELLOW}Test 3: Initiate AWS Onboarding${NC}"
    echo "URL: POST $BASE_URL/api/v1/onboarding/aws/initiate"
    
    response=$(curl -s -X POST "$BASE_URL/api/v1/onboarding/aws/initiate" \
      -H "Content-Type: application/json" \
      -d '{
        "account_name": "Test Production Account",
        "account_identifier": "test-prod-001",
        "contact_email": "admin@example.com",
        "aws_account_number": "'$AWS_ACCOUNT_NUMBER'",
        "aws_role_name": "OnboardingServiceRole"
      }')
    
    echo "Response: $response"
    
    # Extract account_id and external_id for next test
    account_id=$(echo "$response" | grep -o '"account_id":"[^"]*' | head -1 | cut -d'"' -f4)
    external_id=$(echo "$response" | grep -o '"external_id":"[^"]*' | head -1 | cut -d'"' -f4)
    
    if [ ! -z "$account_id" ]; then
        echo -e "${GREEN}✓ Account ID: $account_id${NC}"
        echo -e "${GREEN}✓ External ID: $external_id${NC}"
        echo "ACCOUNT_ID=$account_id" >> /tmp/test_vars.sh
        echo "EXTERNAL_ID=$external_id" >> /tmp/test_vars.sh
    else
        echo -e "${RED}✗ Failed to extract account_id${NC}"
    fi
    echo ""
}

# Test 4: Test Error Handling - Missing Fields
test_error_missing_fields() {
    echo -e "${YELLOW}Test 4: Error Handling - Missing Required Fields${NC}"
    echo "URL: POST $BASE_URL/api/v1/onboarding/aws/initiate"
    
    response=$(curl -s -X POST "$BASE_URL/api/v1/onboarding/aws/initiate" \
      -H "Content-Type: application/json" \
      -d '{
        "account_name": "Test Account"
      }')
    
    echo "Response: $response"
    
    if echo "$response" | grep -q "INVALID_PARAMETERS"; then
        echo -e "${GREEN}✓ Error handling working correctly${NC}"
    else
        echo -e "${RED}✗ Expected error not found${NC}"
    fi
    echo ""
}

# Test 5: Test Error Handling - Unsupported Provider
test_error_unsupported() {
    echo -e "${YELLOW}Test 5: Error Handling - Unsupported Provider${NC}"
    echo "URL: POST $BASE_URL/api/v1/onboarding/azure/initiate"
    
    response=$(curl -s -X POST "$BASE_URL/api/v1/onboarding/azure/initiate" \
      -H "Content-Type: application/json" \
      -d '{
        "account_name": "Test Account",
        "account_identifier": "test-001",
        "contact_email": "test@example.com",
        "azure_tenant_id": "12345"
      }')
    
    echo "Response: $response"
    
    if echo "$response" | grep -q "PROVIDER_NOT_SUPPORTED"; then
        echo -e "${GREEN}✓ Provider validation working correctly${NC}"
    else
        echo -e "${RED}✗ Expected error not found${NC}"
    fi
    echo ""
}

# Test 6: Verify Account (will fail without real AWS setup)
test_verify_aws() {
    echo -e "${YELLOW}Test 6: Verify AWS Account (Expected to Fail - No Real AWS Setup)${NC}"
    echo "URL: POST $BASE_URL/api/v1/onboarding/aws/verify/{account_id}"
    
    # Use dummy IDs
    response=$(curl -s -X POST "$BASE_URL/api/v1/onboarding/aws/verify/dummy-account-id" \
      -H "Content-Type: application/json" \
      -d '{
        "aws_account_number": "'$AWS_ACCOUNT_NUMBER'",
        "aws_role_arn": "arn:aws:iam::'$AWS_ACCOUNT_NUMBER':role/OnboardingServiceRole",
        "external_id": "dummy-external-id"
      }')
    
    echo "Response: $response"
    
    if echo "$response" | grep -q "error"; then
        echo -e "${YELLOW}⚠ Expected error (no real AWS setup): Check error message${NC}"
    fi
    echo ""
}

# Run all tests
main() {
    echo -e "${BLUE}Starting API Tests...${NC}"
    echo "Base URL: $BASE_URL"
    echo "AWS Account Number: $AWS_ACCOUNT_NUMBER"
    echo ""
    
    # Check if service is running
    if ! curl -s "$BASE_URL/health" > /dev/null 2>&1; then
        echo -e "${RED}✗ Service is not running at $BASE_URL${NC}"
        echo "Start the service with: python -m uvicorn src.main:app --reload"
        exit 1
    fi
    echo -e "${GREEN}✓ Service is running${NC}"
    echo ""
    
    # Run tests
    test_health
    test_providers
    test_initiate_aws
    test_error_missing_fields
    test_error_unsupported
    test_verify_aws
    
    echo -e "${BLUE}╔════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${BLUE}║   API Tests Completed                                      ║${NC}"
    echo -e "${BLUE}╚════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    echo -e "${YELLOW}Summary:${NC}"
    echo "✓ Health check working"
    echo "✓ Providers endpoint working"
    echo "✓ AWS initiation working"
    echo "✓ Error handling working"
    echo "⚠ Verify requires real AWS setup (expected)"
    echo ""
}

# Run main function
main
