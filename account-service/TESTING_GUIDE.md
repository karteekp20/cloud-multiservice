# Testing Guide - Cloud Onboarding API

## 📚 Overview

There are 3 ways to test the Cloud Onboarding API:
1. **Unit Tests** (Mocked - Recommended for development)
2. **API Tests** (Manual with curl/Postman - Easy to try)
3. **Integration Tests** (Real AWS - Advanced)

## 🧪 Option 1: Unit Tests (Mocked)

### Why Use Unit Tests?
- ✅ No AWS credentials needed
- ✅ Fast (run in < 5 seconds)
- ✅ No real cloud resources created
- ✅ Great for development and CI/CD
- ✅ Comprehensive coverage (20+ tests)

### Setup

```bash
# Navigate to project directory
cd account-service

# Install test dependencies
pip install -r requirements.txt
pip install pytest pytest-asyncio
```

### Run All Tests

```bash
# Run all tests with verbose output
pytest tests/unit/test_onboarding_strategy.py -v

# Run with test output
pytest tests/unit/test_onboarding_strategy.py -v -s

# Run with coverage report
pytest tests/unit/test_onboarding_strategy.py --cov=app.services --cov-report=html --cov-report=term
```

### Run Specific Tests

```bash
# Test AWS strategy class only
pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy -v

# Test specific test case
pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::test_initiate_onboarding_success -v

# Test factory only
pytest tests/unit/test_onboarding_strategy.py::TestOnboardingStrategyFactory -v

# Test exception handling
pytest tests/unit/test_onboarding_strategy.py -k "exception" -v
```

### What Gets Tested

| Component | Test Case | Status |
|-----------|-----------|--------|
| Configuration | Valid AWS config | ✅ |
| Configuration | Missing config | ✅ |
| Onboarding | Initiation success | ✅ |
| Onboarding | Missing parameters | ✅ |
| CloudFormation | Template generation | ✅ |
| Role Assumption | Success | ✅ |
| Role Assumption | Failure | ✅ |
| Resource Discovery | EC2/S3/RDS/VPCs | ✅ |
| Verification | Success | ✅ |
| Verification | Failure | ✅ |
| Exceptions | All 8 exception types | ✅ |
| Factory | Strategy creation | ✅ |
| Factory | Strategy caching | ✅ |
| Factory | Provider registration | ✅ |

### Expected Output

```
tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::test_strategy_initialization_success PASSED
tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::test_strategy_initialization_missing_config PASSED
tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::test_validate_configuration_success PASSED
...

======================== 20 passed in 2.34s ========================
```

## 🌐 Option 2: API Tests (Manual)

### Why Use API Tests?
- ✅ Test actual API behavior
- ✅ No mocking needed
- ✅ Test error handling
- ✅ Test request/response format
- ✅ Can do manually without code changes

### Prerequisites

```bash
# Terminal 1: Start the service
cd account-service
python -m uvicorn src.main:app --reload
```

### Test Methods

#### A. Using curl (Simple)

**Test 1: Health Check**
```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status":"healthy","service":"account-service"}
```

**Test 2: Get Supported Providers**
```bash
curl http://localhost:8000/api/v1/onboarding/providers/supported
```

Expected response:
```json
{"supported_providers":["aws"]}
```

**Test 3: Initiate AWS Onboarding**
```bash
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My AWS Account",
    "account_identifier": "my-aws-001",
    "contact_email": "admin@example.com",
    "aws_account_number": "123456789012",
    "aws_role_name": "OnboardingServiceRole"
  }'
```

Expected response:
```json
{
  "status": "pending",
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "AWS account onboarding initiated",
  "onboarding_token": "...",
  "external_id": "...",
  "cloudformation_template": "{...}",
  "cloudformation_url": "https://console.aws.amazon.com/...",
  "instructions": "AWS Account Onboarding Instructions...",
  "estimated_time_minutes": 5
}
```

**Test 4: Error - Missing Parameters**
```bash
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My Account"
  }'
```

Expected response (400):
```json
{
  "error": "INVALID_PARAMETERS",
  "message": "aws onboarding requires: account_identifier, contact_email, aws_account_number",
  "provider": "aws",
  "details": {
    "missing_fields": ["account_identifier", "contact_email", "aws_account_number"]
  }
}
```

**Test 5: Error - Unsupported Provider**
```bash
curl -X POST http://localhost:8000/api/v1/onboarding/azure/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My Azure Account",
    "account_identifier": "my-azure-001",
    "contact_email": "admin@example.com",
    "azure_tenant_id": "12345"
  }'
```

Expected response (400):
```json
{
  "error": "PROVIDER_NOT_SUPPORTED",
  "message": "Provider 'azure' is not supported",
  "supported_providers": ["aws"]
}
```

#### B. Using Postman (GUI)

**Step 1: Import Collection**
1. Open Postman
2. Click "Import" → "Import from File"
3. Select `postman_collection.json`
4. Collection imported! ✅

**Step 2: Run Requests**
1. Expand "Health & Status" folder
2. Click "Health Check"
3. Click "Send" button
4. See response in lower panel

**Step 3: Try Other Requests**
- Click any request in the collection
- Modify data if needed
- Click "Send"
- View response

**Step 4: Set Variables**
1. Click "Variables" tab at top
2. Set `base_url` = `http://localhost:8000`
3. Set `aws_account_number` = your AWS account ID
4. All requests will use these values

#### C. Using Bash Script (Automated)

```bash
# Make script executable
chmod +x test_api.sh

# Run all API tests
./test_api.sh

# Run with custom AWS account number
AWS_ACCOUNT_NUMBER=987654321098 ./test_api.sh

# Run with custom base URL
BASE_URL=http://localhost:8001 ./test_api.sh
```

### What Gets Tested

- Health endpoint
- Provider list
- AWS onboarding initiation
- Error handling (missing fields)
- Error handling (unsupported provider)
- Response format
- HTTP status codes

## 🔐 Option 3: Integration Tests (Real AWS)

### Why Use Integration Tests?
- ✅ Test with real AWS resources
- ✅ Verify role assumption works
- ✅ Discover actual resources
- ✅ End-to-end testing

### Prerequisites

```bash
# AWS credentials must be configured
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_ACCOUNT_ID=123456789012

# Or use AWS credentials file ~/.aws/credentials
[default]
aws_access_key_id = your_key
aws_secret_access_key = your_secret
```

### Setup Steps

**Step 1: Create IAM Role in Your AWS Account**

```bash
# 1. Note your AWS account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
echo "Your AWS Account ID: $AWS_ACCOUNT_ID"

# 2. Create a trust policy JSON file
cat > trust-policy.json << EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "AWS": "arn:aws:iam::$AWS_ACCOUNT_ID:root"
      },
      "Action": "sts:AssumeRole"
    }
  ]
}
EOF

# 3. Create the IAM role
aws iam create-role \
  --role-name OnboardingServiceRole \
  --assume-role-policy-document file://trust-policy.json

# 4. Attach read-only policy
aws iam attach-role-policy \
  --role-name OnboardingServiceRole \
  --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess

# 5. Get the role ARN
ROLE_ARN=$(aws iam get-role --role-name OnboardingServiceRole --query 'Role.Arn' --output text)
echo "Role ARN: $ROLE_ARN"
```

**Step 2: Run Integration Test**

```bash
# Start service
python -m uvicorn src.main:app --reload

# In another terminal, test
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Real AWS Account",
    "account_identifier": "real-aws-001",
    "contact_email": "admin@example.com",
    "aws_account_number": "'$AWS_ACCOUNT_ID'",
    "aws_role_name": "OnboardingServiceRole"
  }'

# Extract account_id from response
ACCOUNT_ID="550e8400-e29b-41d4-a716-446655440000"

# Verify account
curl -X POST http://localhost:8000/api/v1/onboarding/aws/verify/$ACCOUNT_ID \
  -H "Content-Type: application/json" \
  -d '{
    "aws_account_number": "'$AWS_ACCOUNT_ID'",
    "aws_role_arn": "'$ROLE_ARN'",
    "external_id": "external-id-from-initiate"
  }'
```

**Step 3: Cleanup**

```bash
# Delete the IAM role
aws iam delete-role --role-name OnboardingServiceRole
```

## 📋 Complete Testing Checklist

### Before Testing
- [ ] Service code is updated with new routes
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] No syntax errors

### Unit Tests
- [ ] All tests pass: `pytest tests/unit/test_onboarding_strategy.py -v`
- [ ] Coverage > 80%: `pytest tests/unit/test_onboarding_strategy.py --cov`
- [ ] All 20+ tests pass

### API Tests
- [ ] Health endpoint works: `curl http://localhost:8000/health`
- [ ] Swagger UI loads: `http://localhost:8000/docs`
- [ ] Initiate endpoint works
- [ ] Error handling works (missing fields)
- [ ] Error handling works (unsupported provider)
- [ ] Response format is correct

### Integration Tests (Optional)
- [ ] AWS credentials configured
- [ ] IAM role created in AWS
- [ ] Verification endpoint works with real AWS

### Performance
- [ ] CloudFormation template generated < 1 second
- [ ] Onboarding response < 2 seconds
- [ ] No memory leaks
- [ ] Can handle multiple concurrent requests

## 🐛 Troubleshooting

### Issue: "Service is not running"

```bash
# Make sure service is started
python -m uvicorn src.main:app --reload

# Check if port 8000 is in use
lsof -i :8000

# Use different port if needed
python -m uvicorn src.main:app --reload --port 8001
```

### Issue: "Module not found"

```bash
# Make sure you're in the right directory
cd account-service

# Install dependencies
pip install -r requirements.txt

# Add to Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)/src"
```

### Issue: "Tests fail with AWS errors"

This is expected if you don't have real AWS credentials. Tests use mocks.

```bash
# Verify mocks are working
pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy -v

# If mocks fail, check boto3 import
python -c "import boto3; print('boto3 installed')"
```

### Issue: "Swagger not loading"

FastAPI generates Swagger automatically. If it's not loading:

1. Check service is running: `curl http://localhost:8000/`
2. Try direct URL: `http://localhost:8000/docs`
3. Check browser console for errors
4. Try incognito/private window

## 📊 Test Data Summary

| Type | Location | Usage |
|------|----------|-------|
| Unit Tests | `tests/unit/test_onboarding_strategy.py` | pytest command |
| Postman | `postman_collection.json` | Import into Postman |
| API Script | `test_api.sh` | `./test_api.sh` |
| Curl Examples | `API_DOCUMENTATION.md` | Copy-paste curl commands |

## 🎯 Quick Start (5 Minutes)

```bash
# Terminal 1: Start service
cd account-service
python -m uvicorn src.main:app --reload

# Terminal 2: Run tests
cd account-service
pytest tests/unit/test_onboarding_strategy.py -v

# Terminal 3: Test API manually
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/onboarding/providers/supported

# Open browser
http://localhost:8000/docs  # Swagger UI
```

## 📚 Test File Locations

```
account-service/
├── tests/
│   └── unit/
│       └── test_onboarding_strategy.py    ← Unit tests
├── postman_collection.json                 ← Postman tests
├── test_api.sh                             ← Bash test script
├── API_DOCUMENTATION.md                    ← API docs + examples
└── TESTING_GUIDE.md                        ← This file
```

## ✅ Success Criteria

All tests passing means:
✅ Architecture is sound
✅ Error handling works
✅ AWS integration works (with mocks)
✅ API responds correctly
✅ Code is production-ready

## 🔗 Related Documents

- **API Reference**: `API_DOCUMENTATION.md`
- **Architecture**: `ONBOARDING_ARCHITECTURE.md`
- **Code Examples**: `QUICK_REFERENCE.md`
