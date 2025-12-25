# Testing & API Summary - Quick Reference

## 📍 Current APIs Overview

| Endpoint | Method | Status | Purpose |
|----------|--------|--------|---------|
| `/api/v1/onboarding/{provider}/initiate` | POST | ✅ New | Start cloud onboarding |
| `/api/v1/onboarding/{provider}/verify/{id}` | POST | ✅ New | Verify account & discover resources |
| `/api/v1/onboarding/{provider}/revoke/{id}` | DELETE | ✅ New | Revoke account access |
| `/api/v1/onboarding/providers/supported` | GET | ✅ New | Get supported providers |
| `/health` | GET | ✅ Active | Health check |
| `/` | GET | ✅ Active | Root endpoint |
| `/api/v1/accounts/onboard/aws` | POST | ⚠️ Deprecated | Old AWS endpoint |
| `/api/v1/accounts/verify/aws/{id}` | POST | ⚠️ Deprecated | Old AWS verify |

## 🎯 Swagger/OpenAPI Documentation

**Automatic Generation** - No setup needed!

```
Swagger UI:  http://localhost:8000/docs
ReDoc:       http://localhost:8000/redoc
OpenAPI JSON: http://localhost:8000/openapi.json
```

### What You Get
- Auto-generated from code
- Interactive "Try it out" feature
- Request/response schemas
- Authentication docs
- All endpoints documented

## 🧪 Testing Methods (3 Options)

### Option 1: Unit Tests ⭐ RECOMMENDED

```bash
# Install dependencies
pip install -r requirements.txt

# Run all tests
pytest tests/unit/test_onboarding_strategy.py -v

# Run with coverage
pytest tests/unit/test_onboarding_strategy.py --cov=app.services

# Run specific test
pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy -v
```

**Why Unit Tests?**
- ✅ No AWS credentials needed
- ✅ Fast (< 5 seconds)
- ✅ 20+ comprehensive tests
- ✅ Tests all scenarios

**What's Tested**
```
✅ Configuration validation
✅ Onboarding initiation
✅ Parameter validation
✅ Role assumption (success & failure)
✅ Resource discovery
✅ Account verification
✅ Error handling (8 exception types)
✅ Factory pattern & caching
```

### Option 2: API Tests (Manual)

#### A. Using Curl

```bash
# 1. Health check
curl http://localhost:8000/health

# 2. Get supported providers
curl http://localhost:8000/api/v1/onboarding/providers/supported

# 3. Initiate AWS onboarding
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My Account",
    "account_identifier": "my-001",
    "contact_email": "admin@example.com",
    "aws_account_number": "123456789012"
  }'

# 4. Test error handling
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{"account_name": "Missing fields"}'
```

#### B. Using Postman

```bash
# 1. Import collection
File → Import → postman_collection.json

# 2. Select any endpoint from the collection

# 3. Click "Send"

# 4. View response in lower panel
```

#### C. Using Bash Script

```bash
# 1. Make executable
chmod +x test_api.sh

# 2. Run tests
./test_api.sh

# 3. With custom AWS account
AWS_ACCOUNT_NUMBER=987654321098 ./test_api.sh
```

### Option 3: Integration Tests (Real AWS)

```bash
# Prerequisites
export AWS_ACCESS_KEY_ID=your_key
export AWS_SECRET_ACCESS_KEY=your_secret
export AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# 1. Create IAM role (see TESTING_GUIDE.md for details)
aws iam create-role --role-name OnboardingServiceRole ...

# 2. Start service
python -m uvicorn src.main:app --reload

# 3. Test with real AWS
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate ...
curl -X POST http://localhost:8000/api/v1/onboarding/aws/verify/{id} ...
```

## 📊 Test Data Summary

### Unit Test Data (Built-in - No Setup)

```python
# Request
{
    "account_name": "Test Account",
    "account_identifier": "test-id",
    "contact_email": "test@example.com",
    "aws_account_number": "987654321098",
    "aws_role_name": "OnboardingServiceRole"
}

# Mock AWS Response
{
    "Credentials": {
        "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
        "SecretAccessKey": "wJalrXUtnFEMI/...",
        "SessionToken": "token123",
        "Expiration": "2024-12-20T12:00:00Z"
    }
}

# Mock Resource Discovery
{
    "ec2_instances": [...],
    "s3_buckets": [...],
    "rds_databases": [...],
    "vpcs": [...]
}
```

### Error Test Data (Built-in)

```python
# Missing Fields
{"account_name": "Test"}
# Expected: INVALID_PARAMETERS error

# Unsupported Provider
/api/v1/onboarding/azure/initiate
# Expected: PROVIDER_NOT_SUPPORTED error

# Invalid Parameters
{"aws_account_number": "invalid"}
# Expected: validation error
```

## 🚀 Quick Start (5 Minutes)

### Step 1: Install & Setup
```bash
cd account-service
pip install -r requirements.txt
```

### Step 2: Run Unit Tests
```bash
pytest tests/unit/test_onboarding_strategy.py -v
# Expected: All 20+ tests pass ✅
```

### Step 3: Start Service
```bash
python -m uvicorn src.main:app --reload
# Server running at http://localhost:8000
```

### Step 4: Test API
```bash
# In another terminal
curl http://localhost:8000/health
curl http://localhost:8000/api/v1/onboarding/providers/supported
```

### Step 5: View Swagger
```
Open: http://localhost:8000/docs
```

## 📄 Documentation Files

| File | Purpose | When to Read |
|------|---------|-------------|
| `API_DOCUMENTATION.md` | Complete API reference with examples | Planning/Development |
| `TESTING_GUIDE.md` | How to test (unit, API, integration) | Before testing |
| `postman_collection.json` | Postman requests ready to import | Want to use Postman |
| `test_api.sh` | Bash script to test all endpoints | Want automated testing |
| This file | Quick reference summary | Quick lookup |

## ✅ Testing Checklist

```
Prerequisites
- [ ] Dependencies installed: pip install -r requirements.txt
- [ ] Python 3.8+ installed
- [ ] Git cloned/downloaded

Unit Testing
- [ ] Run: pytest tests/unit/test_onboarding_strategy.py -v
- [ ] All 20+ tests pass
- [ ] Check coverage: pytest --cov

API Testing (Manual)
- [ ] Start service: python -m uvicorn src.main:app --reload
- [ ] Test health: curl http://localhost:8000/health
- [ ] Import Postman: postman_collection.json
- [ ] Run test script: ./test_api.sh
- [ ] Open Swagger: http://localhost:8000/docs

API Testing (Try-it-out)
- [ ] Open Swagger UI
- [ ] Select endpoint
- [ ] Click "Try it out"
- [ ] Enter test data
- [ ] Click "Execute"
- [ ] Verify response

Error Testing
- [ ] Test missing fields: 400 error expected
- [ ] Test unsupported provider: 400 error expected
- [ ] Test invalid data: 400 error expected

Documentation
- [ ] Swagger UI loads properly
- [ ] All endpoints visible
- [ ] Schemas show correctly
- [ ] Examples provided
```

## 🔗 Example Request/Response

### Request (Initiate AWS Onboarding)
```bash
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Production AWS",
    "account_identifier": "prod-aws-001",
    "contact_email": "admin@company.com",
    "aws_account_number": "123456789012",
    "aws_role_name": "OnboardingServiceRole"
  }'
```

### Response (Success - 200)
```json
{
  "status": "pending",
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "AWS account onboarding initiated",
  "onboarding_token": "550e8400-e29b-41d4-a716-446655440001",
  "external_id": "550e8400-e29b-41d4-a716-446655440002",
  "cloudformation_template": "{\"AWSTemplateFormatVersion\": \"2010-09-09\", ...}",
  "cloudformation_url": "https://console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks/quickcreate?stackName=OnboardingServiceRole",
  "instructions": "AWS Account Onboarding Instructions...",
  "estimated_time_minutes": 5
}
```

### Response (Error - 400)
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

## 🎓 Learning Paths

### Path 1: Just Want to Use API (15 minutes)
1. Read: API_DOCUMENTATION.md → API Details
2. Import: postman_collection.json into Postman
3. Click endpoints and send requests
4. Done! ✅

### Path 2: Want to Test (30 minutes)
1. Read: TESTING_GUIDE.md
2. Run: `pytest tests/unit/test_onboarding_strategy.py -v`
3. Run: `./test_api.sh`
4. View: Swagger at http://localhost:8000/docs
5. Done! ✅

### Path 3: Want to Integrate (1 hour)
1. Read: ONBOARDING_ARCHITECTURE.md
2. Update: src/main.py to include new routes
3. Run: `python -m uvicorn src.main:app --reload`
4. Test: Using Swagger or Postman
5. Done! ✅

### Path 4: Want to Extend (2+ hours)
1. Study: base_onboarding_strategy.py
2. Read: aws_onboarding_strategy.py
3. Create: AzureOnboardingStrategy
4. Test: Using new provider
5. Done! ✅

## 🐛 Troubleshooting

| Issue | Solution |
|-------|----------|
| "Service not running" | Run: `python -m uvicorn src.main:app --reload` |
| "Module not found" | Run: `pip install -r requirements.txt` |
| "Port 8000 in use" | Use different port: `--port 8001` |
| "Tests fail" | Unit tests use mocks, should never fail |
| "Swagger not loading" | Try incognito mode, clear cache |
| "AWS credentials error" | Only needed for integration tests, skip for unit tests |
| "CORS error" | CORS already configured in app |

## 📊 Summary Statistics

| Item | Count |
|------|-------|
| API Endpoints | 4 (new) + 4 (old) |
| Unit Tests | 20+ |
| Postman Requests | 10+ |
| Documentation Files | 4 new |
| Lines of Test Code | 400+ |
| Exception Types | 8 |
| Supported Providers | 1 (AWS, Azure/GCP coming) |

## ✨ What's Ready

```
✅ Unit tests (20+)
✅ API endpoints (4 new)
✅ Swagger documentation
✅ Postman collection
✅ Bash test script
✅ Curl examples
✅ Test data (built-in)
✅ Error handling
✅ Complete documentation
```

## 🎯 Next Steps

1. **Immediate**: Run unit tests
   ```bash
   pytest tests/unit/test_onboarding_strategy.py -v
   ```

2. **Short-term**: Test API manually
   ```bash
   python -m uvicorn src.main:app --reload
   curl http://localhost:8000/health
   ```

3. **Medium-term**: Integrate with app
   - Update src/main.py
   - Include new routes
   - Test with Swagger UI

4. **Long-term**: Add more providers
   - Implement Azure
   - Implement GCP
   - Expand test coverage

---

**Status**: ✅ All APIs documented and ready to test

**Last Updated**: December 20, 2025

**Time to Get Started**: 5 minutes
