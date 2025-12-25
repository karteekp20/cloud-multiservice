# Quick Reference: Refactored Cloud Onboarding

## File Structure

```
account-service/
├── src/app/
│   ├── core/
│   │   ├── exceptions.py          (NEW) - Custom exception hierarchy
│   │   ├── enums.py              (NEW) - CloudProvider, OnboardingStatus, ResourceType
│   │   ├── config.py             (existing)
│   │   └── logging.py            (existing)
│   ├── services/
│   │   ├── base_onboarding_strategy.py      (NEW) - Abstract base class
│   │   ├── aws_onboarding_strategy.py       (REFACTORED) - AWS implementation
│   │   ├── onboarding_factory.py            (NEW) - Factory pattern
│   │   └── aws_service.py                   (DEPRECATED) - Old AWS service
│   └── routes/
│       ├── onboarding.py         (NEW) - Unified provider-agnostic routes
│       └── accounts.py           (DEPRECATED) - Old AWS-specific routes
└── tests/unit/
    └── test_onboarding_strategy.py (NEW) - Complete test suite
```

## How to Use

### 1. **Initiate AWS Onboarding**

```bash
curl -X POST http://localhost:8000/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Production",
    "account_identifier": "prod-123",
    "contact_email": "admin@company.com",
    "aws_account_number": "987654321098",
    "aws_role_name": "OnboardingServiceRole"
  }'
```

Response:
```json
{
  "status": "pending",
  "account_id": "acc-uuid",
  "onboarding_token": "token-uuid",
  "external_id": "ext-uuid",
  "cloudformation_template": "...",
  "cloudformation_url": "...",
  "instructions": "..."
}
```

### 2. **Verify AWS Account**

```bash
curl -X POST http://localhost:8000/api/v1/onboarding/aws/verify/acc-uuid \
  -H "Content-Type: application/json" \
  -d '{
    "aws_account_number": "987654321098",
    "aws_role_arn": "arn:aws:iam::987654321098:role/OnboardingServiceRole",
    "external_id": "ext-uuid"
  }'
```

Response:
```json
{
  "status": "verified",
  "account_id": "acc-uuid",
  "message": "AWS account successfully verified",
  "resources_discovered": {
    "total_ec2_instances": 5,
    "total_s3_buckets": 3,
    "total_rds_databases": 2,
    "total_vpcs": 2
  }
}
```

### 3. **Revoke Account Access**

```bash
curl -X DELETE http://localhost:8000/api/v1/onboarding/aws/revoke/acc-uuid
```

### 4. **Get Supported Providers**

```bash
curl http://localhost:8000/api/v1/onboarding/providers/supported
```

Response:
```json
{
  "supported_providers": ["aws"]
}
```

## Adding a New Provider (e.g., Azure)

### Step 1: Create Strategy Class

```python
# app/services/azure_onboarding_strategy.py

from app.services.base_onboarding_strategy import CloudOnboardingStrategy

class AzureOnboardingRequest(OnboardingRequest):
    azure_tenant_id: str
    azure_subscription_id: str

class AzureOnboardingStrategy(CloudOnboardingStrategy):
    async def validate_configuration(self) -> bool:
        # Validate Azure config
        pass
    
    async def initiate_onboarding(self, request: AzureOnboardingRequest):
        # Azure OAuth flow
        pass
    
    async def verify_account(self, account_id: str, **kwargs):
        # Verify Azure account
        pass
    
    async def discover_resources(self, account_id: str, **kwargs):
        # Discover Azure resources
        pass
    
    async def revoke_access(self, account_id: str) -> bool:
        return True
    
    def get_provider_name(self) -> str:
        return "azure"
```

### Step 2: Register with Factory

```python
# In app/services/onboarding_factory.py

from app.services.azure_onboarding_strategy import AzureOnboardingStrategy

OnboardingStrategyFactory.register_strategy("azure", AzureOnboardingStrategy)
```

### Step 3: Update Routes (Optional)

```python
# In app/routes/onboarding.py

if provider.lower() == "azure":
    request = AzureOnboardingRequest(
        account_name=account_name,
        account_identifier=account_identifier,
        contact_email=contact_email,
        azure_tenant_id=provider_params.get("azure_tenant_id"),
        azure_subscription_id=provider_params.get("azure_subscription_id")
    )
```

### Step 4: Works Immediately!

```bash
# Azure onboarding now available
curl -X POST http://localhost:8000/api/v1/onboarding/azure/initiate \
  -d '{
    "account_name": "Azure Prod",
    "account_identifier": "azure-prod",
    "contact_email": "admin@company.com",
    "azure_tenant_id": "...",
    "azure_subscription_id": "..."
  }'
```

## Exception Handling Reference

### Configuration Error
```python
# Raised when config is missing
try:
    strategy = OnboardingStrategyFactory.create_strategy("aws")
except ConfigurationError as e:
    print(e.details["missing_config"])  # ["AWS_ACCOUNT_ID", "AWS_REGION"]
```

### Invalid Parameters
```python
# Raised when onboarding request is incomplete
try:
    await strategy.initiate_onboarding(request)
except InvalidOnboardingParametersError as e:
    print(e.details["missing_fields"])  # ["aws_account_number"]
```

### Role Assumption Error
```python
# Raised when AssumeRole fails (AWS-specific)
try:
    await strategy.verify_account(...)
except RoleAssumptionError as e:
    print(e.details["reason"])  # "Access denied"
```

### Resource Discovery Error
```python
# Raised when resource discovery fails
try:
    await strategy.discover_resources(...)
except ResourceDiscoveryError as e:
    print(e.details["resource_type"])  # "ec2" or "s3" or "rds"
```

## Testing Patterns

### Test 1: Mock Strategy

```python
from unittest.mock import patch

with patch("app.services.aws_onboarding_strategy.boto3.client"):
    strategy = AwsOnboardingStrategy()
    response = await strategy.initiate_onboarding(request)
    assert response.status == "pending"
```

### Test 2: Mock Factory

```python
strategy = OnboardingStrategyFactory.create_strategy("aws")
with patch.object(strategy, "verify_account") as mock_verify:
    mock_verify.return_value = VerificationResponse(...)
    response = await strategy.verify_account(account_id)
```

### Test 3: Exception Testing

```python
with pytest.raises(RoleAssumptionError) as exc_info:
    strategy._assume_customer_role("invalid", "invalid")

assert exc_info.value.error_code == "ROLE_ASSUMPTION_FAILED"
```

## Running Tests

```bash
# Run all onboarding tests
pytest tests/unit/test_onboarding_strategy.py -v

# Run specific test class
pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy -v

# Run specific test
pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::test_initiate_onboarding_success -v

# With coverage
pytest tests/unit/test_onboarding_strategy.py --cov=app.services --cov-report=html
```

## Deprecated vs New Endpoints

| Operation | OLD (Deprecated) | NEW (Unified) |
|-----------|------------------|---------------|
| Initiate | `POST /api/v1/accounts/onboard/aws` | `POST /api/v1/onboarding/aws/initiate` |
| Verify | `POST /api/v1/accounts/verify/aws/{id}` | `POST /api/v1/onboarding/aws/verify/{id}` |
| List | `GET /api/v1/accounts/` | (same, using database) |
| Get | `GET /api/v1/accounts/{id}` | (same, using database) |

## Error Response Format

All errors follow this format:

```json
{
  "error": "ERROR_CODE",
  "message": "Human-readable error message",
  "provider": "aws|azure|gcp",
  "details": {
    "additional": "context"
  }
}
```

Common error codes:
- `PROVIDER_NOT_SUPPORTED` - Unknown provider
- `CONFIG_ERROR` - Missing configuration
- `INVALID_PARAMETERS` - Missing required fields
- `AUTH_FAILED` - Authentication failed
- `ROLE_ASSUMPTION_FAILED` - AWS AssumeRole failed
- `DISCOVERY_FAILED` - Resource discovery failed
- `VERIFICATION_FAILED` - Account verification failed

## Environment Variables

```bash
# AWS Configuration
AWS_ACCOUNT_ID=123456789012
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...

# (Future) Azure Configuration
AZURE_TENANT_ID=...
AZURE_SUBSCRIPTION_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...

# (Future) GCP Configuration
GCP_PROJECT_ID=...
GCP_SERVICE_ACCOUNT_JSON=...
```

## Key Classes

| Class | Location | Purpose |
|-------|----------|---------|
| `CloudOnboardingStrategy` | `base_onboarding_strategy.py` | Abstract interface for all providers |
| `AwsOnboardingStrategy` | `aws_onboarding_strategy.py` | AWS implementation |
| `OnboardingStrategyFactory` | `onboarding_factory.py` | Creates/manages strategy instances |
| `CloudOnboardingException` | `exceptions.py` | Base exception for all errors |
| `CloudProvider` | `enums.py` | Enum of supported providers |

## Architecture Principles

✅ **Strategy Pattern** - Different providers, same interface  
✅ **Factory Pattern** - Centralized strategy creation  
✅ **Custom Exceptions** - Specific error handling per scenario  
✅ **Async/Await** - Modern, non-blocking operations  
✅ **Dependency Injection** - Loosely coupled components  
✅ **SOLID Principles** - Single responsibility, open/closed, etc.

## Links

- Architecture: `ONBOARDING_ARCHITECTURE.md`
- Refactoring Details: `REFACTORING_SUMMARY.md`
- Code: `app/services/`, `app/routes/`, `app/core/`
- Tests: `tests/unit/test_onboarding_strategy.py`
