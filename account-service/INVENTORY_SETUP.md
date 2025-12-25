# Inventory Module Setup & Integration

Step-by-step guide to integrate the inventory module into your application.

## 1. Database Migration

Add inventory models to your database migration:

```bash
# In alembic/env.py, import inventory models
from app.inventory.models import (
    EC2Instance, S3Bucket, RDSInstance, SecurityGroup, IAMRole, VPC,
    ResourceVulnerability, ScanResult
)

# Run migration
alembic revision --autogenerate -m "Add inventory models"
alembic upgrade head
```

Tables created:
- `ec2_instances`
- `s3_buckets`
- `rds_instances`
- `security_groups`
- `iam_roles`
- `vpcs`
- `resource_vulnerabilities`
- `scan_results`

## 2. Update Main Application

Register inventory routes in `src/main.py`:

```python
from fastapi import FastAPI
from app.routes import accounts, onboarding
from app.inventory.routes import router as inventory_router

app = FastAPI()

# Register routers
app.include_router(accounts.router)
app.include_router(onboarding.router)
app.include_router(inventory_router)  # Add this
```

## 3. Update Onboarding Strategy

Trigger inventory discovery when account is verified.

In `src/app/services/aws_onboarding_strategy.py`:

```python
from fastapi import BackgroundTasks
from app.inventory.service import InventoryService

class AWSOnboardingStrategy(BaseOnboardingStrategy):
    
    async def verify_account(
        self,
        account: CloudAccount,
        session: Session,
        background_tasks: BackgroundTasks = None
    ) -> Dict[str, Any]:
        """Verify AWS account and trigger inventory discovery"""
        
        # ... existing verification logic ...
        
        if verification_succeeds:
            # Update account
            account.onboarding_status = OnboardingState.VERIFIED
            account.role_arn = role_arn
            account.verified_at = datetime.utcnow()
            session.add(account)
            session.commit()
            
            # Trigger background inventory discovery
            if background_tasks:
                inventory_service = InventoryService(session)
                background_tasks.add_task(
                    inventory_service.discover_all_resources,
                    account=account,
                    regions=['us-east-1', 'us-west-2']  # Or customer's regions
                )
            
            return {
                'status': 'verified',
                'message': 'Account verified, inventory discovery started'
            }
```

Update the verification endpoint to pass `background_tasks`:

```python
@router.post("/api/v1/onboarding/{provider}/verify/{token}")
async def verify_account(
    provider: str,
    token: str,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    """Verify account with background inventory discovery"""
    
    factory = OnboardingFactory()
    strategy = factory.get_strategy(provider)
    
    result = await strategy.verify_account(
        account=cloud_account,
        session=session,
        background_tasks=background_tasks  # Pass this
    )
    
    return result
```

## 4. Configuration

Add optional inventory configuration to `.env`:

```env
# Inventory Discovery
INVENTORY_AUTO_DISCOVER=true
INVENTORY_DEFAULT_REGIONS=us-east-1,us-west-2,eu-west-1
INVENTORY_DISCOVERY_TIMEOUT_SECONDS=300

# Vulnerability Scanning
VULNERABILITY_AUTO_SCAN=true
VULNERABILITY_SCAN_INTERVAL_DAYS=7
VULNERABILITY_SCAN_TIMEOUT_SECONDS=600

# Inventory Retention
INVENTORY_RETENTION_DAYS=90
SCAN_RESULTS_RETENTION_DAYS=365
```

Add to `src/app/core/config.py`:

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Inventory settings
    INVENTORY_AUTO_DISCOVER: bool = True
    INVENTORY_DEFAULT_REGIONS: str = "us-east-1,us-west-2,eu-west-1"
    INVENTORY_DISCOVERY_TIMEOUT_SECONDS: int = 300
    
    # Vulnerability scanning
    VULNERABILITY_AUTO_SCAN: bool = True
    VULNERABILITY_SCAN_INTERVAL_DAYS: int = 7
    VULNERABILITY_SCAN_TIMEOUT_SECONDS: int = 600
    
    @property
    def inventory_regions(self) -> list:
        return self.INVENTORY_DEFAULT_REGIONS.split(',')

settings = Settings()
```

## 5. Error Handling

The inventory module is resilient to failures:

- If one resource type fails, others continue
- Failed scans are logged but don't block onboarding
- Partial results saved with error information
- Retry logic can be added to background tasks

```python
# Example: Add retry logic
from tenacity import retry, stop_after_attempt, wait_exponential

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=2, max=10)
)
async def discover_with_retry(account: CloudAccount, session: Session):
    inventory_service = InventoryService(session)
    return await inventory_service.discover_all_resources(account)
```

## 6. Testing

Test inventory discovery in isolation:

```python
# tests/test_inventory.py
import pytest
from app.models import CloudAccount, OnboardingState
from app.inventory.service import InventoryService

@pytest.mark.asyncio
async def test_discover_resources(session, mock_aws_credentials):
    """Test resource discovery"""
    
    # Create test account
    account = CloudAccount(
        id=1,
        account_name="Test Account",
        provider="aws",
        external_account_id="123456789012",
        external_id="test-external-id",
        role_arn="arn:aws:iam::123456789012:role/OnboardingRole",
        onboarding_status=OnboardingState.VERIFIED
    )
    session.add(account)
    session.commit()
    
    # Discover resources
    inventory_service = InventoryService(session)
    result = await inventory_service.discover_all_resources(account)
    
    assert result['status'] == 'success'
    assert result['resources_discovered']['ec2'] >= 0
```

Test vulnerability scanning:

```python
@pytest.mark.asyncio
async def test_vulnerability_scan(session, test_account_with_resources):
    """Test vulnerability scanning"""
    
    scanner = VulnerabilityScanner(session)
    result = await scanner.scan_account(test_account_with_resources)
    
    assert result['vulnerabilities_found'] >= 0
    assert 'by_severity' in result
    assert all(k in result['by_severity'] for k in ['critical', 'high', 'medium', 'low'])
```

## 7. Monitoring

Add logging for inventory operations:

```python
# src/app/core/logging.py
import logging

# Create inventory logger
inventory_logger = logging.getLogger("app.inventory")
inventory_logger.setLevel(logging.INFO)

# Add handler for inventory events
handler = logging.FileHandler("logs/inventory.log")
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
handler.setFormatter(formatter)
inventory_logger.addHandler(handler)
```

Monitor key events:
- Inventory discovery started/completed
- Vulnerability scans completed
- Critical vulnerabilities detected
- Remediation actions

## 8. Usage Examples

### Example 1: Check Inventory After Onboarding

```bash
# Trigger discovery
curl -X POST http://localhost:8000/api/v1/inventory/accounts/1/discover

# Check status
curl http://localhost:8000/api/v1/inventory/accounts/1

# Response:
# {
#   "account_id": 1,
#   "resources": {
#     "ec2_instances": 5,
#     "s3_buckets": 3,
#     "rds_databases": 2
#   },
#   "vulnerabilities": {
#     "total": 12,
#     "critical": 2,
#     "high": 4,
#     "medium": 5,
#     "low": 1,
#     "open": 11
#   },
#   "last_scan": {
#     "timestamp": "2024-01-15T10:30:00Z",
#     "status": "completed",
#     "total_scanned": 10
#   }
# }
```

### Example 2: View EC2 Instances

```bash
curl http://localhost:8000/api/v1/inventory/accounts/1/resources/ec2

# Response:
# {
#   "count": 5,
#   "instances": [
#     {
#       "instance_id": "i-1234567890abcdef0",
#       "instance_name": "web-server-01",
#       "instance_type": "t3.medium",
#       "state": "running",
#       "region": "us-east-1",
#       "public_ip": "54.123.45.67",
#       "security_groups": ["sg-12345678"],
#       "tags": {"Environment": "production"}
#     },
#     ...
#   ]
# }
```

### Example 3: Scan for Vulnerabilities

```bash
# Trigger scan
curl -X POST http://localhost:8000/api/v1/inventory/accounts/1/scan-vulnerabilities

# View critical vulnerabilities
curl "http://localhost:8000/api/v1/inventory/accounts/1/vulnerabilities?severity=critical"

# Response:
# {
#   "account_id": 1,
#   "summary": {
#     "total": 2,
#     "critical": 2,
#     "high": 0,
#     "medium": 0,
#     "low": 0,
#     "open": 2
#   },
#   "vulnerabilities": [
#     {
#       "id": 1,
#       "resource_type": "security_group",
#       "resource_id": "sg-12345678",
#       "title": "SSH open to public",
#       "severity": "critical",
#       "remediation_status": "open",
#       "remediation_steps": "Remove inbound rule 22/tcp from 0.0.0.0/0"
#     },
#     ...
#   ]
# }
```

### Example 4: Mark Vulnerability as Resolved

```bash
curl -X PATCH http://localhost:8000/api/v1/inventory/accounts/1/vulnerabilities/1/remediate

# Response:
# {
#   "status": "success",
#   "vulnerability_id": 1,
#   "remediation_status": "resolved"
# }
```

## 9. Performance Considerations

**Resource Discovery:**
- Runs in background (non-blocking)
- Timeout: 5 minutes (configurable)
- Bulk inserts for performance
- Partial results saved on timeout

**Vulnerability Scanning:**
- Runs in background
- Timeout: 10 minutes (configurable)
- Multiple scanners run in parallel
- Results cached until next scan

**Database:**
- Composite indexes on common queries
- Archive old scan results monthly
- Retention policy: 90 days for inventory, 365 days for scans

## 10. Next Steps

1. Run database migrations
2. Update main application routes
3. Update onboarding strategy
4. Add configuration to `.env`
5. Test end-to-end flow
6. Monitor logs during first discovery
7. Implement compliance scanning (Phase 2)
8. Integrate with remediation engine (Phase 3)
