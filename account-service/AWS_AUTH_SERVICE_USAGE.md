# AWS Authentication Service Usage Guide

This guide explains how to use the new `AwsAuthService` and `InventoryService` for authenticated access to verified customer AWS accounts.

## Overview

After a customer account is verified during onboarding, their AWS details are stored in the database:

- **role_arn**: The IAM role to assume (e.g., `arn:aws:iam::123456789:role/OnboardingServiceRole`)
- **external_id**: Security token for additional validation
- **external_account_id**: Customer's AWS account number

These credentials are used to authenticate future operations without storing long-lived keys.

## Architecture

```
CloudAccount (verified)
├── role_arn
├── external_id
└── external_account_id
         ↓
    AwsAuthService
    ├── assume_role() → temporary credentials
    ├── get_ec2_client()
    ├── get_s3_client()
    ├── get_rds_client()
    ├── get_iam_client()
    ├── get_cloudformation_client()
    ├── get_ce_client() [Cost Explorer]
    └── validate_account_access()
         ↓
    InventoryService
    ├── discover_all_resources()
    ├── discover_ec2_instances()
    ├── discover_s3_buckets()
    ├── discover_rds_databases()
    └── discover_vpcs()
```

## Usage Examples

### 1. Basic Authentication

```python
from app.models import CloudAccount
from app.services.aws_auth_service import AwsAuthService

auth_service = AwsAuthService()

# Get temporary credentials for a verified account
credentials = auth_service.get_verified_account_credentials(
    account=verified_account,
    session_name="MyCustomService",
    duration_seconds=3600
)

# Use credentials
print(credentials['access_key'])
print(credentials['expires_at'])
```

### 2. Create AWS Clients

```python
from app.services.aws_auth_service import AwsAuthService

auth_service = AwsAuthService()

# Get EC2 client for a specific region
ec2_client = auth_service.get_ec2_client(
    account=verified_account,
    region='us-east-1'
)

# List instances
response = ec2_client.describe_instances()

# Get S3 client (region-agnostic)
s3_client = auth_service.get_s3_client(account=verified_account)

# List buckets
response = s3_client.list_buckets()

# Get RDS client
rds_client = auth_service.get_rds_client(
    account=verified_account,
    region='us-west-2'
)

# List databases
response = rds_client.describe_db_instances()
```

### 3. Discover Resources

```python
from app.services.inventory_service import InventoryService

inventory_service = InventoryService()

# Discover all resources in account
resources = await inventory_service.discover_all_resources(
    account=verified_account,
    regions=['us-east-1', 'us-west-2', 'eu-west-1']
)

print(f"EC2 instances: {len(resources['ec2_instances'])}")
print(f"S3 buckets: {len(resources['s3_buckets'])}")
print(f"RDS databases: {len(resources['rds_databases'])}")
print(f"VPCs: {len(resources['vpcs'])}")
```

### 4. Validate Account Access

```python
from app.services.aws_auth_service import AwsAuthService

auth_service = AwsAuthService()

# Verify we can access the account
is_valid = auth_service.validate_account_access(account=verified_account)

if is_valid:
    print("Account access verified!")
else:
    print("Failed to access account")
```

## API Endpoint Example

Create an endpoint to trigger resource discovery:

```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlmodel import Session

from app.core.database import get_session
from app.models import CloudAccount
from app.services.inventory_service import InventoryService
from app.repositories.accounts import AccountRepository

router = APIRouter(prefix="/api/v1", tags=["inventory"])
inventory_service = InventoryService()

@router.post("/accounts/{account_id}/inventory/discover")
async def discover_inventory(
    account_id: int,
    session: Session = Depends(get_session)
):
    """Trigger resource discovery for a verified account."""
    
    repo = AccountRepository(session)
    account = repo.get_by_id(account_id)
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    if account.onboarding_status.value != 'verified':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Account status is {account.onboarding_status.value}, must be verified"
        )
    
    try:
        resources = await inventory_service.discover_all_resources(account)
        
        return {
            "status": "success",
            "account_id": account_id,
            "resources": resources
        }
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Discovery failed: {str(e)}"
        )


@router.get("/accounts/{account_id}/inventory")
async def get_inventory(
    account_id: int,
    session: Session = Depends(get_session)
):
    """Get cached inventory for an account."""
    
    repo = AccountRepository(session)
    account = repo.get_by_id(account_id)
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    return {
        "account_id": account_id,
        "resources_count": account.resources_count,
        "last_sync": account.last_resource_sync,
        "sync_status": account.resource_sync_status
    }
```

## Error Handling

```python
from botocore.exceptions import ClientError
from app.services.aws_auth_service import AwsAuthService

auth_service = AwsAuthService()

try:
    credentials = auth_service.get_verified_account_credentials(account)
except ValueError as e:
    # Account not verified or missing required fields
    print(f"Validation error: {e}")
except ClientError as e:
    # AWS API error (e.g., role not found, permission denied)
    error_code = e.response['Error']['Code']
    error_message = e.response['Error']['Message']
    print(f"AWS error {error_code}: {error_message}")
```

## Security Considerations

1. **Temporary Credentials**: All credentials are temporary (1 hour default) and never stored
2. **External ID**: Always used for additional validation when available
3. **Role Trust**: Customers control access via CloudFormation trust policy
4. **Session Names**: Help track which service is accessing the account
5. **No Long-Lived Keys**: Unlike storing customer API keys, we use role assumption

## Configuration

Required in `.env`:

```env
AWS_ACCOUNT_ID=123456789012          # Your AWS account ID
AWS_REGION=us-east-1                 # Default region
```

## Adding New AWS Services

To add a new AWS service (e.g., Lambda, DynamoDB):

```python
# In AwsAuthService
def get_lambda_client(
    self,
    account: CloudAccount,
    region: str = 'us-east-1'
) -> Optional[Any]:
    """Get boto3 Lambda client."""
    try:
        credentials = self.get_verified_account_credentials(
            account,
            session_name="LambdaService"
        )
        
        lambda_client = boto3.client(
            'lambda',
            region_name=region,
            aws_access_key_id=credentials['access_key'],
            aws_secret_access_key=credentials['secret_key'],
            aws_session_token=credentials['session_token']
        )
        
        return lambda_client
    except Exception as e:
        logger.error(f"Failed to create Lambda client: {str(e)}")
        return None
```

## Next Steps

1. **Cost Analysis**: Use `get_ce_client()` to fetch cost data
2. **Compliance Scanning**: Use `get_iam_client()` to audit IAM policies
3. **Automated Backup**: Create backup resources across accounts
4. **Performance Monitoring**: Aggregate metrics from multiple accounts
5. **Auto-scaling**: Manage resources based on usage patterns
