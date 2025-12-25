# Cloud Onboarding Architecture

## Overview

The onboarding system uses the **Strategy Pattern** to support multiple cloud providers (AWS, Azure, GCP) with loose coupling, easy testing, and extensibility.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────┐
│              FastAPI Routes Layer                    │
│  /onboarding/{provider}/initiate                     │
│  /onboarding/{provider}/verify/{account_id}          │
│  /onboarding/{provider}/revoke/{account_id}          │
└──────────────────────┬──────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────┐
│       OnboardingStrategyFactory (Dispatcher)         │
│  - Creates strategy instances                        │
│  - Caches provider strategies                        │
│  - Validates provider support                        │
└──────────────────────┬──────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│     AWS      │ │    Azure     │ │     GCP      │
│  Strategy    │ │   Strategy   │ │   Strategy   │
│              │ │              │ │              │
│ -Assume Role │ │ -OAuth Flow  │ │ -Service Acc │
│ -CF Template │ │ -Resource    │ │ -Resource    │
│ -Discovery   │ │   Discovery  │ │   Discovery  │
└──────────────┘ └──────────────┘ └──────────────┘
        │              │              │
        └──────────────┼──────────────┘
                       │
        ┌──────────────┴──────────────┐
        ▼                             ▼
┌─────────────────────┐     ┌─────────────────────┐
│ Custom Exceptions   │     │  Enums              │
│                     │     │                     │
│ -CloudOnboarding    │     │ -CloudProvider      │
│  Exception          │     │ -OnboardingStatus   │
│ -Provider Auth Error│     │ -ResourceType       │
│ -Role Assumption    │     │                     │
│  Error              │     │                     │
│ -Resource Discovery │     │                     │
│  Error              │     │                     │
└─────────────────────┘     └─────────────────────┘
```

## Core Components

### 1. **Base Strategy Interface** (`base_onboarding_strategy.py`)

Abstract base class defining the contract for all cloud provider strategies:

```python
class CloudOnboardingStrategy(ABC):
    @abstractmethod
    async def validate_configuration(self) -> bool: ...
    
    @abstractmethod
    async def initiate_onboarding(request: OnboardingRequest) -> OnboardingResponse: ...
    
    @abstractmethod
    async def verify_account(account_id: str, **kwargs) -> VerificationResponse: ...
    
    @abstractmethod
    async def discover_resources(account_id: str, **kwargs) -> Dict[str, Any]: ...
    
    @abstractmethod
    async def revoke_access(account_id: str) -> bool: ...
    
    @abstractmethod
    def get_provider_name(self) -> str: ...
```

**Benefits:**
- Clear contract for all providers
- Easy to mock for testing
- Enforces consistency across implementations

### 2. **Provider Implementations** (e.g., `aws_onboarding_strategy.py`)

Concrete implementation for each cloud provider:

```python
class AwsOnboardingStrategy(CloudOnboardingStrategy):
    # AWS-specific logic:
    # - CloudFormation template generation
    # - STS AssumeRole calls
    # - Resource discovery (EC2, S3, RDS, VPCs)
    # - Proper error handling
```

**AWS-Specific Error Handling:**
- `RoleAssumptionError` - When AssumeRole fails
- `ResourceDiscoveryError` - When resource discovery fails
- `VerificationError` - When verification fails

### 3. **Strategy Factory** (`onboarding_factory.py`)

Factory pattern for creating and caching strategy instances:

```python
class OnboardingStrategyFactory:
    @classmethod
    def create_strategy(provider: str) -> CloudOnboardingStrategy:
        # Create or retrieve cached instance
        
    @classmethod
    def register_strategy(provider: str, strategy_class):
        # Register new provider dynamically
```

**Features:**
- Instance caching (avoid repeated initialization)
- Provider registration for extensibility
- Validation of supported providers

### 4. **Exception Hierarchy** (`core/exceptions.py`)

Custom exception classes for proper error handling:

```
CloudOnboardingException (Base)
├── ProviderNotSupportedError
├── ProviderAuthenticationError
├── InvalidOnboardingParametersError
├── RoleAssumptionError (AWS-specific)
├── ResourceDiscoveryError
├── VerificationError
└── ConfigurationError
```

### 5. **Unified API Routes** (`routes/onboarding.py`)

Provider-agnostic endpoints that work with any cloud provider:

```
POST   /onboarding/{provider}/initiate
       - Initiates onboarding for any supported provider
       
POST   /onboarding/{provider}/verify/{account_id}
       - Verifies account and discovers resources
       
DELETE /onboarding/{provider}/revoke/{account_id}
       - Revokes account access
       
GET    /onboarding/providers/supported
       - Lists supported providers
```

## Request/Response Flow

### Example: AWS Onboarding

**1. Initiate Onboarding**
```
POST /onboarding/aws/initiate

Request:
{
  "account_name": "Production",
  "account_identifier": "prod-123",
  "contact_email": "admin@company.com",
  "aws_account_number": "987654321098",
  "aws_role_name": "OnboardingServiceRole"
}

Response:
{
  "status": "pending",
  "account_id": "acc-uuid-123",
  "onboarding_token": "token-uuid-456",
  "external_id": "ext-uuid-789",
  "cloudformation_template": "...",
  "cloudformation_url": "https://console.aws.amazon.com/...",
  "instructions": "Deploy the CloudFormation template in your AWS account...",
  "estimated_time_minutes": 5
}
```

**2. Verify Account**
```
POST /onboarding/aws/verify/acc-uuid-123?
     aws_account_number=987654321098&
     aws_role_arn=arn:aws:iam::987654321098:role/OnboardingServiceRole&
     external_id=ext-uuid-789

Response:
{
  "status": "verified",
  "account_id": "acc-uuid-123",
  "message": "AWS account successfully verified",
  "resources_discovered": {
    "total_ec2_instances": 5,
    "total_s3_buckets": 3,
    "total_rds_databases": 2,
    "total_vpcs": 2,
    "discovered_at": "2024-01-15T10:30:00Z"
  }
}
```

## Adding a New Cloud Provider

### Step 1: Create Strategy Class

```python
# azure_onboarding_strategy.py
class AzureOnboardingStrategy(CloudOnboardingStrategy):
    async def validate_configuration(self) -> bool: ...
    async def initiate_onboarding(self, request: OnboardingRequest) -> OnboardingResponse: ...
    # ... implement other methods
```

### Step 2: Register with Factory

```python
# In onboarding_factory.py
from app.services.azure_onboarding_strategy import AzureOnboardingStrategy

OnboardingStrategyFactory.register_strategy("azure", AzureOnboardingStrategy)
```

### Step 3: Update Routes (Optional)

Routes can accept provider-specific parameters dynamically:

```python
if provider.lower() == "azure":
    request = AzureOnboardingRequest(
        account_name=account_name,
        account_identifier=account_identifier,
        contact_email=contact_email,
        azure_tenant_id=provider_params.get("azure_tenant_id"),
        azure_subscription_id=provider_params.get("azure_subscription_id")
    )
```

## Testing

The architecture is designed for easy testing:

### Unit Test Example

```python
@pytest.mark.asyncio
async def test_initiate_onboarding_success():
    # Create strategy
    with patch("app.services.aws_onboarding_strategy.boto3.client"):
        strategy = AwsOnboardingStrategy()
    
    # Create mock request
    request = AwsOnboardingRequest(...)
    
    # Test method
    response = await strategy.initiate_onboarding(request)
    
    assert response.status == "pending"
    assert response.account_id is not None
```

### Key Testing Benefits

1. **Mockable Interfaces** - Abstract base class makes mocking easy
2. **No Global State** - Factory caching is manageable
3. **Clear Dependencies** - Each strategy imports only what it needs
4. **Testable Exceptions** - Custom exceptions for specific error scenarios

## Error Handling Strategy

### 1. **Configuration Errors** (at initialization)
Raised when AWS credentials, regions, or other config is missing.

```python
try:
    strategy = OnboardingStrategyFactory.create_strategy("aws")
except ConfigurationError as e:
    log.error(f"Missing config: {e.details['missing_config']}")
```

### 2. **Onboarding Errors** (during initiation)
Raised when onboarding parameters are invalid.

```python
try:
    response = await strategy.initiate_onboarding(request)
except InvalidOnboardingParametersError as e:
    return {"error": e.error_code, "missing": e.details["missing_fields"]}
```

### 3. **Runtime Errors** (during verification/discovery)
Raised when cloud provider calls fail.

```python
try:
    await strategy.verify_account(account_id, **params)
except RoleAssumptionError as e:
    return {"error": "ROLE_ASSUMPTION_FAILED", "reason": e.details["reason"]}
except ResourceDiscoveryError as e:
    return {"error": "DISCOVERY_FAILED", "resource_type": e.details["resource_type"]}
```

## API Response Format

All API endpoints follow a consistent error response format:

**Success Response:**
```json
{
  "status": "verified",
  "account_id": "...",
  "message": "...",
  "resources_discovered": { ... }
}
```

**Error Response:**
```json
{
  "error": "VERIFICATION_FAILED",
  "message": "Failed to verify AWS account: ...",
  "provider": "aws",
  "details": { ... }
}
```

## Configuration Requirements

### AWS

```python
# .env
AWS_ACCOUNT_ID=123456789012
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
```

### Azure (Future)

```python
AZURE_TENANT_ID=...
AZURE_SUBSCRIPTION_ID=...
AZURE_CLIENT_ID=...
AZURE_CLIENT_SECRET=...
```

### GCP (Future)

```python
GCP_PROJECT_ID=...
GCP_SERVICE_ACCOUNT_JSON=...
```

## Database Schema (Future)

Once DB is connected, these models will be persisted:

```sql
CREATE TABLE cloud_accounts (
  id UUID PRIMARY KEY,
  provider VARCHAR(50),
  account_name VARCHAR(255),
  account_identifier VARCHAR(255),
  contact_email VARCHAR(255),
  status VARCHAR(50),  -- pending, verified, failed
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);

CREATE TABLE onboarding_tokens (
  id UUID PRIMARY KEY,
  account_id UUID FOREIGN KEY,
  token VARCHAR(255),
  external_id VARCHAR(255),
  expires_at TIMESTAMP
);

CREATE TABLE discovered_resources (
  id UUID PRIMARY KEY,
  account_id UUID FOREIGN KEY,
  resource_type VARCHAR(50),  -- compute, storage, database, network
  provider_resource_id VARCHAR(255),
  metadata JSONB,
  discovered_at TIMESTAMP
);
```

## Summary

This architecture provides:

✅ **Extensibility** - Add new providers by implementing one interface  
✅ **Testability** - Mock-friendly design with clear dependencies  
✅ **Error Handling** - Custom exceptions for specific scenarios  
✅ **Reusability** - Same routes work for all providers  
✅ **Maintainability** - Separation of concerns, DRY principle  
