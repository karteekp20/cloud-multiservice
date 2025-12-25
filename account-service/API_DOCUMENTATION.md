# Cloud Onboarding API Documentation

## 📍 Current APIs

### Active APIs (Old - Deprecated)

1. **POST /api/v1/accounts/onboard/aws**
   - Status: ⚠️ DEPRECATED (but still works)
   - Initiates AWS account onboarding
   - Parameter: account_name, account_identifier, contact_email, aws_account_number

2. **POST /api/v1/accounts/verify/aws/{account_id}**
   - Status: ⚠️ DEPRECATED (but still works)
   - Verifies AWS account and discovers resources
   - Parameter: aws_account_number, aws_role_arn, external_id

3. **GET /api/v1/accounts/**
   - Status: ⚠️ DEPRECATED
   - Lists all cloud accounts (returns 404 - DB not connected)

4. **GET /api/v1/accounts/{account_id}**
   - Status: ⚠️ DEPRECATED
   - Gets specific cloud account (returns 404 - DB not connected)

### New APIs (Refactored - Ready to Use)

**IMPORTANT**: These are NEW and need to be enabled in `src/main.py`

1. **POST /api/v1/onboarding/{provider}/initiate**
   - Status: ✅ NEW & READY
   - Initiates cloud account onboarding for any provider (aws, azure, gcp)
   - Works for: AWS (done), Azure (future), GCP (future)

2. **POST /api/v1/onboarding/{provider}/verify/{account_id}**
   - Status: ✅ NEW & READY
   - Verifies account and discovers resources
   - Works for: AWS (done), Azure (future), GCP (future)

3. **DELETE /api/v1/onboarding/{provider}/revoke/{account_id}**
   - Status: ✅ NEW & READY
   - Revokes account access
   - Works for: AWS (done), Azure (future), GCP (future)

4. **GET /api/v1/onboarding/providers/supported**
   - Status: ✅ NEW & READY
   - Returns list of supported providers
   - Response: `["aws"]` (Azure/GCP when implemented)

### Health & Status APIs

5. **GET /health**
   - Status: ✅ ACTIVE
   - Health check endpoint
   - Response: `{"status": "healthy", "service": "account-service"}`

6. **GET /**
   - Status: ✅ ACTIVE
   - Root endpoint
   - Response: Service info and version

## 🔄 How to Enable New APIs

Edit `src/main.py` and add the new router:

```python
# Import the new router
from app.routes import health, onboarding

# Register routes
app.include_router(health.router)
app.include_router(onboarding.router)  # ADD THIS LINE

# Keep old routes for backward compatibility (optional)
# app.include_router(accounts.router)
```

Then restart the service.

## 📊 API Details

### 1. Initiate AWS Onboarding

**Endpoint**: `POST /api/v1/onboarding/aws/initiate`

**Request**:
```json
{
  "account_name": "Production AWS",
  "account_identifier": "prod-aws-001",
  "contact_email": "admin@company.com",
  "aws_account_number": "987654321098",
  "aws_role_name": "OnboardingServiceRole"
}
```

**Response (Success 200)**:
```json
{
  "status": "pending",
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "AWS account onboarding initiated",
  "onboarding_token": "550e8400-e29b-41d4-a716-446655440001",
  "external_id": "550e8400-e29b-41d4-a716-446655440002",
  "cloudformation_template": "{\"AWSTemplateFormatVersion\": \"2010-09-09\", ...}",
  "cloudformation_url": "https://console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks/quickcreate?stackName=OnboardingServiceRole",
  "instructions": "AWS Account Onboarding Instructions:\n\n1. Click the CloudFormation link provided\n2. Review the template...",
  "estimated_time_minutes": 5
}
```

**Response (Error 400)**:
```json
{
  "error": "INVALID_PARAMETERS",
  "message": "aws onboarding requires: aws_account_number",
  "provider": "aws",
  "details": {
    "missing_fields": ["aws_account_number"]
  }
}
```

### 2. Verify AWS Account

**Endpoint**: `POST /api/v1/onboarding/aws/verify/{account_id}`

**URL Parameters**:
- `account_id`: The onboarding account ID from initiate step

**Request Query Parameters**:
```
?aws_account_number=987654321098&
aws_role_arn=arn:aws:iam::987654321098:role/OnboardingServiceRole&
external_id=550e8400-e29b-41d4-a716-446655440002
```

**Response (Success 200)**:
```json
{
  "status": "verified",
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "AWS account successfully verified",
  "resources_discovered": {
    "total_ec2_instances": 5,
    "total_s3_buckets": 3,
    "total_rds_databases": 2,
    "total_vpcs": 2,
    "discovered_at": "2024-12-20T10:30:00Z"
  }
}
```

**Response (Error 400)**:
```json
{
  "error": "ROLE_ASSUMPTION_FAILED",
  "message": "Failed to assume role in customer account: Access denied",
  "provider": "aws",
  "details": {
    "account_id": "987654321098",
    "role_arn": "arn:aws:iam::987654321098:role/OnboardingServiceRole",
    "reason": "Access denied"
  }
}
```

### 3. Revoke Account Access

**Endpoint**: `DELETE /api/v1/onboarding/aws/revoke/{account_id}`

**URL Parameters**:
- `account_id`: The account ID to revoke

**Response (Success 200)**:
```json
{
  "status": "revoked",
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "AWS account access revoked successfully"
}
```

### 4. Get Supported Providers

**Endpoint**: `GET /api/v1/onboarding/providers/supported`

**Response (Success 200)**:
```json
{
  "supported_providers": ["aws"]
}
```

## 📚 Swagger/OpenAPI

### Enable Swagger UI

FastAPI automatically generates Swagger documentation!

1. **Start the service**:
   ```bash
   cd account-service
   python -m uvicorn src.main:app --reload
   ```

2. **Open Swagger UI**:
   ```
   http://localhost:8000/docs
   ```

3. **Open ReDoc**:
   ```
   http://localhost:8000/redoc
   ```

### What You'll See

- All endpoints with request/response schemas
- Try-it-out feature to test endpoints
- Auto-generated documentation from code

### To Add Better Swagger Docs

Add descriptions to routes:

```python
@router.post(
    "/onboarding/{provider}/initiate",
    summary="Initiate Cloud Account Onboarding",
    description="Starts the onboarding process for a cloud account",
    tags=["onboarding"]
)
async def initiate_onboarding(...):
    """
    Initiates cloud account onboarding.
    
    This endpoint starts the onboarding workflow for any supported cloud provider.
    The response includes a CloudFormation template (for AWS) that the customer
    must deploy in their account to establish cross-account access.
    """
```

## 🧪 Test Data & How to Run Tests

### Option 1: Unit Tests (Mocked - No AWS Needed)

```bash
# Run all tests
cd account-service
pytest tests/unit/test_onboarding_strategy.py -v

# Run specific test
pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::test_initiate_onboarding_success -v

# Run with coverage
pytest tests/unit/test_onboarding_strategy.py --cov=app.services --cov-report=html
```

**Test Data (Built-in - No Setup Needed)**:

```python
# AWS Onboarding Request Test Data
AwsOnboardingRequest(
    account_name="Test Account",
    account_identifier="test-id",
    contact_email="test@example.com",
    aws_account_number="987654321098",
    aws_role_name="OnboardingServiceRole"
)

# Mock AWS Response
{
    "Credentials": {
        "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
        "SecretAccessKey": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
        "SessionToken": "token123",
        "Expiration": datetime.utcnow()
    }
}
```

### Option 2: Manual API Testing (No AWS Needed - Mock Responses)

**Test 1: Check Health**
```bash
curl http://localhost:8000/health
```

**Test 2: Get Supported Providers**
```bash
curl http://localhost:8000/api/v1/onboarding/providers/supported
```

**Test 3: Initiate AWS Onboarding (Mock)**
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

**Test 4: Test Error Handling**
```bash
# Missing required field
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My AWS Account",
    "account_identifier": "my-aws-001",
    "contact_email": "admin@example.com"
  }'

# Expected response:
# {
#   "error": "INVALID_PARAMETERS",
#   "message": "aws onboarding requires: aws_account_number",
#   ...
# }
```

**Test 5: Unsupported Provider**
```bash
curl http://localhost:8000/api/v1/onboarding/unsupported/initiate

# Expected response:
# {
#   "error": "PROVIDER_NOT_SUPPORTED",
#   ...
# }
```

### Option 3: Integration Testing with Real AWS (Advanced)

Requires valid AWS credentials:

```bash
# 1. Get AWS account ID
AWS_ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

# 2. Deploy CloudFormation template from onboarding response
# (Customer would do this in their AWS account)

# 3. Verify account with real role
curl -X POST http://localhost:8000/api/v1/onboarding/aws/verify/{account_id} \
  -H "Content-Type: application/json" \
  -d '{
    "aws_account_number": "987654321098",
    "aws_role_arn": "arn:aws:iam::987654321098:role/OnboardingServiceRole",
    "external_id": "your-external-id"
  }'
```

## 📋 Test Scenarios

### Scenario 1: Happy Path (Success)

```bash
# Step 1: Initiate onboarding
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Prod Account",
    "account_identifier": "prod-001",
    "contact_email": "admin@company.com",
    "aws_account_number": "123456789012"
  }'

# Response: account_id, onboarding_token, external_id
# Save: account_id, external_id

# Step 2: Customer deploys CloudFormation template (in their AWS account)
# (This creates the IAM role)

# Step 3: Verify account
curl -X POST http://localhost:8000/api/v1/onboarding/aws/verify/{account_id} \
  -H "Content-Type: application/json" \
  -d '{
    "aws_account_number": "123456789012",
    "aws_role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole",
    "external_id": "external-id-from-step-1"
  }'

# Response: verified status with resources discovered
```

### Scenario 2: Error - Missing Parameters

```bash
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Prod Account"
    # Missing other required fields
  }'

# Response 400:
# {
#   "error": "INVALID_PARAMETERS",
#   "message": "aws onboarding requires: account_identifier, contact_email, aws_account_number",
#   "provider": "aws"
# }
```

### Scenario 3: Error - Invalid Provider

```bash
curl -X POST http://localhost:8000/api/v1/onboarding/azure/initiate \
  -H "Content-Type: application/json" \
  -d '{...}'

# Response 400:
# {
#   "error": "PROVIDER_NOT_SUPPORTED",
#   "message": "Provider 'azure' is not supported",
#   "supported_providers": ["aws"]
# }
```

## 🛠️ How to Test Step-by-Step

### Step 1: Install Dependencies

```bash
cd account-service
pip install -r requirements.txt
```

### Step 2: Start the Service

```bash
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### Step 3: Run Unit Tests

```bash
# In another terminal
pytest tests/unit/test_onboarding_strategy.py -v
```

### Step 4: Manual API Testing

```bash
# Test health
curl http://localhost:8000/health

# Test providers
curl http://localhost:8000/api/v1/onboarding/providers/supported

# Test initiate (no AWS credentials needed)
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Test",
    "account_identifier": "test-001",
    "contact_email": "test@example.com",
    "aws_account_number": "123456789012"
  }'
```

### Step 5: View Swagger Documentation

Open browser:
```
http://localhost:8000/docs
```

Click on any endpoint → Try it out → Enter data → Execute

## 📊 Test Data Summary

| Test Case | Data Type | Source | Notes |
|-----------|-----------|--------|-------|
| Unit Tests | Mocked AWS | `test_onboarding_strategy.py` | No AWS credentials needed |
| API Tests | JSON | curl/Postman | No AWS credentials needed |
| Integration | Real AWS | Your AWS account | Optional, requires AWS setup |

## ✅ Quick Testing Checklist

- [ ] Service starts without errors
- [ ] Health endpoint works: `curl http://localhost:8000/health`
- [ ] Swagger UI loads: `http://localhost:8000/docs`
- [ ] Unit tests pass: `pytest tests/unit/test_onboarding_strategy.py -v`
- [ ] Initiate endpoint works: `curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate -d {...}`
- [ ] Error handling works: Test with invalid data
- [ ] Provider validation works: Test with unsupported provider

## 🔗 Related Documentation

- **API Usage**: `QUICK_REFERENCE.md`
- **Error Handling**: `QUICK_REFERENCE.md` → Error Response Format
- **Architecture**: `ONBOARDING_ARCHITECTURE.md`
- **Testing Details**: `QUICK_REFERENCE.md` → Testing Patterns
