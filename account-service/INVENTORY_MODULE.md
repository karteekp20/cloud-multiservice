# Inventory Module Architecture

Complete guide to the inventory discovery, storage, and vulnerability scanning system.

## Overview

The inventory module provides:

1. **Resource Discovery** - Discovers EC2, S3, RDS, Security Groups, IAM Roles, VPCs
2. **Resource Storage** - Stores detailed metadata and relationships
3. **Vulnerability Scanning** - Automated security scanning of resources
4. **Inventory Management** - Query and manage discovered resources

```
CloudAccount (verified)
         ↓
    InventoryService
    ├── ResourceRegistry (factory pattern)
    │   ├── EC2Handler
    │   ├── S3Handler
    │   ├── RDSHandler
    │   ├── SecurityGroupHandler
    │   ├── IAMRoleHandler
    │   └── VPCHandler
    └── Repositories
        ├── EC2Repository
        ├── S3Repository
        ├── RDSRepository
        ├── SecurityGroupRepository
        ├── VulnerabilityRepository
        └── ScanResultRepository
             ↓
        VulnerabilityScanner
        ├── EC2SecurityGroupScanner
        ├── S3BucketScanner
        ├── RDSSecurityScanner
        └── EC2SecurityScanner
```

## Architecture Components

### 1. Models (`app/inventory/models.py`)

**Resource Models:**
- `EC2Instance` - EC2 instances with security group references
- `S3Bucket` - S3 buckets with encryption and access control
- `RDSInstance` - RDS databases with connection and security details
- `SecurityGroup` - Security groups with inbound/outbound rules
- `IAMRole` - IAM roles with trust policies and attached policies
- `VPC` - VPCs with CIDR and DNS configuration

**Vulnerability Models:**
- `ResourceVulnerability` - Vulnerability findings with severity and remediation steps
- `ScanResult` - Scan history and statistics

Key design choices:
- JSON columns for flexible metadata and relationships
- Separate models per resource type (not generic)
- Each resource links to `cloud_account_id` (multi-tenancy)
- Inbound/outbound rules stored as JSON for flexibility

### 2. Resource Registry (`app/inventory/resource_registry.py`)

Factory pattern for managing resource discovery:

```python
# Register handlers
registry = ResourceRegistry()  # Auto-registers all handlers

# Get handler for resource type
handler = registry.get_handler('ec2')

# Discover resources
resources = await handler.discover(account, auth_service, regions=['us-east-1'])

# Parse raw AWS response into model fields
parsed = handler.parse_resource(raw_aws_response)
```

Each handler:
- Implements `ScanStrategy` interface
- Provides `discover()` method for resource discovery
- Provides `parse_resource()` method to convert AWS API responses to model fields
- Handles errors per resource type

### 3. Repositories (`app/inventory/repositories.py`)

Data access layer for each resource type:

```python
# EC2 Repository
ec2_repo = EC2Repository(session)
instances = ec2_repo.get_by_account(account_id)
running = ec2_repo.get_running_instances(account_id)
instances_in_vpc = ec2_repo.get_by_vpc(account_id, vpc_id)

# S3 Repository
s3_repo = S3Repository(session)
buckets = s3_repo.get_by_account(account_id)
unencrypted = s3_repo.get_unencrypted_buckets(account_id)
public = s3_repo.get_public_buckets(account_id)

# Vulnerability Repository
vuln_repo = VulnerabilityRepository(session)
vulns = vuln_repo.get_by_account(account_id)
critical = vuln_repo.get_critical_vulnerabilities(account_id)
summary = vuln_repo.summary(account_id)  # Counts by severity
```

### 4. Inventory Service (`app/inventory/service.py`)

Main orchestration service:

```python
inventory_service = InventoryService(session)

# Discover all resources
result = await inventory_service.discover_all_resources(
    account,
    regions=['us-east-1', 'us-west-2'],
    resource_types=['ec2', 's3', 'rds']  # Optional, defaults to all
)

# Get inventory summary
inventory = inventory_service.get_account_inventory(account_id)
# Returns:
# {
#     'resources': {'ec2_instances': 5, 's3_buckets': 3, ...},
#     'vulnerabilities': {'total': 12, 'critical': 2, 'high': 4, ...},
#     'last_scan': {'timestamp': ..., 'status': ..., 'total_scanned': ...}
# }

# Get resource details with vulnerabilities
details = inventory_service.get_resource_details('ec2', instance_id)
```

### 5. Vulnerability Scanner (`app/inventory/vulnerability/scanner.py`)

Automated security scanning:

**Available Scanners:**

1. **EC2SecurityGroupScanner**
   - Detects SSH/RDP (22, 3389) open to 0.0.0.0/0
   - Detects HTTP/HTTPS open to public (low severity)
   - Returns: CRITICAL, HIGH, LOW findings

2. **S3BucketScanner**
   - Missing encryption (HIGH)
   - Allows public access (CRITICAL)
   - Versioning not enabled (MEDIUM)

3. **RDSSecurityScanner**
   - Database not encrypted (HIGH)
   - Publicly accessible (CRITICAL)
   - Multi-AZ not enabled (MEDIUM)

4. **EC2SecurityScanner**
   - Public IP without security groups (HIGH)
   - IMDSv1 usage (MEDIUM)

**Usage:**

```python
scanner = VulnerabilityScanner(session)

# Scan entire account
result = await scanner.scan_account(account)
# Returns: {
#     'vulnerabilities_found': 15,
#     'by_severity': {
#         'critical': 2,
#         'high': 5,
#         'medium': 6,
#         'low': 2
#     },
#     'scan_timestamp': datetime,
#     'scan_duration_seconds': 45
# }

# Scan specific resource type
vulns = await scanner.scan_resource_type(account, 's3')
```

## API Endpoints

```
POST   /api/v1/inventory/accounts/{account_id}/discover
       → Trigger background resource discovery

POST   /api/v1/inventory/accounts/{account_id}/scan-vulnerabilities
       → Trigger background vulnerability scan

GET    /api/v1/inventory/accounts/{account_id}
       → Get inventory summary

GET    /api/v1/inventory/accounts/{account_id}/resources/ec2
GET    /api/v1/inventory/accounts/{account_id}/resources/s3
GET    /api/v1/inventory/accounts/{account_id}/resources/rds
       → List resources by type

GET    /api/v1/inventory/accounts/{account_id}/vulnerabilities
       → Get vulnerabilities (queryable by severity, status)

GET    /api/v1/inventory/accounts/{account_id}/vulnerabilities/{resource_id}
       → Get vulnerabilities for specific resource

PATCH  /api/v1/inventory/accounts/{account_id}/vulnerabilities/{vuln_id}/remediate
       → Mark vulnerability as resolved
```

## Integration with Onboarding

When onboarding succeeds, trigger inventory discovery:

```python
# In aws_onboarding_strategy.py or verification endpoint

from app.inventory.service import InventoryService

# After verification succeeds
if cloud_account.onboarding_status == OnboardingState.VERIFIED:
    # Trigger background inventory discovery
    background_tasks.add_task(
        InventoryService(session).discover_all_resources,
        account=cloud_account,
        regions=['us-east-1', 'us-west-2']  # Customer's regions
    )
```

Event-driven approach:

```python
# Optional: Create EventBus for notifications

from enum import Enum

class AccountEvent(str, Enum):
    VERIFICATION_SUCCEEDED = "verification_succeeded"
    VERIFICATION_FAILED = "verification_failed"

# Publish event when account verified
event_bus.publish(
    AccountEvent.VERIFICATION_SUCCEEDED,
    payload={
        'account_id': cloud_account.id,
        'timestamp': datetime.utcnow()
    }
)

# Subscribe to event in inventory module
@event_bus.on(AccountEvent.VERIFICATION_SUCCEEDED)
async def on_account_verified(event):
    inventory_service = InventoryService(session)
    await inventory_service.discover_all_resources(event['account'])
```

## Database Schema

Indexes optimized for common queries:

```python
# EC2Instance
idx_ec2_account_region (account_id, region)
idx_ec2_instance_id (instance_id) - unique
idx_ec2_state (state)

# S3Bucket
idx_s3_account_name (account_id, bucket_name) - unique
idx_s3_region (region)

# ResourceVulnerability
idx_vuln_account_id (account_id)
idx_vuln_resource_type (resource_type)
idx_vuln_severity (severity)
idx_vuln_status (remediation_status)

# ScanResult
idx_scan_account_id (account_id)
idx_scan_status (status)
idx_scan_timestamp (scan_timestamp)
```

## Usage Example - Complete Flow

```python
from fastapi import BackgroundTasks
from app.inventory.service import InventoryService
from app.inventory.vulnerability.scanner import VulnerabilityScanner

# 1. Trigger discovery when account verified
@app.post("/api/v1/onboarding/aws/verify/{token}")
async def verify_account(
    token: str,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    # ... verification logic ...
    
    if verification_success:
        cloud_account.onboarding_status = OnboardingState.VERIFIED
        session.add(cloud_account)
        session.commit()
        
        # Start background discovery
        background_tasks.add_task(
            InventoryService(session).discover_all_resources,
            account=cloud_account
        )
        
        return {"status": "verified"}


# 2. Check inventory status
@app.get("/api/v1/accounts/{account_id}/inventory")
def get_inventory(account_id: int, session: Session = Depends(get_session)):
    inventory_service = InventoryService(session)
    return inventory_service.get_account_inventory(account_id)


# 3. Scan for vulnerabilities
@app.post("/api/v1/accounts/{account_id}/security/scan")
async def trigger_security_scan(
    account_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    account = session.get(CloudAccount, account_id)
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    background_tasks.add_task(
        VulnerabilityScanner(session).scan_account,
        account=account
    )
    
    return {"status": "scan_started"}


# 4. View vulnerabilities
@app.get("/api/v1/accounts/{account_id}/security/vulnerabilities")
def list_vulnerabilities(
    account_id: int,
    severity: str = None,
    session: Session = Depends(get_session)
):
    from app.inventory.repositories import VulnerabilityRepository
    
    vuln_repo = VulnerabilityRepository(session)
    vulns = vuln_repo.get_by_account(account_id)
    
    if severity == 'critical':
        vulns = [v for v in vulns if v.severity == VulnerabilitySeverity.CRITICAL]
    
    return {
        'total': len(vulns),
        'vulnerabilities': [v.dict() for v in vulns]
    }
```

## Future Enhancements

1. **Extended Vulnerability Scanners**
   - IAM policy analyzer (overly permissive roles)
   - EBS snapshot scanner (unencrypted, public)
   - Lambda scanner (code vulnerabilities via Snyk/Sonarqube)
   - Network ACL analyzer

2. **Compliance Scanning**
   - CIS Benchmarks
   - PCI DSS compliance checks
   - HIPAA compliance checks
   - SOC 2 requirements

3. **Integration with Third-party Scanners**
   - AWS Config rules
   - Prowler framework
   - CloudMapper
   - Dome9 / Check Point

4. **Automated Remediation**
   - Auto-enable encryption
   - Auto-restrict security groups
   - Auto-enable MFA, backups, etc.

5. **Resource Relationships & Dependency Mapping**
   - EC2 → SecurityGroups → VPC mapping
   - Lambda → RDS connections
   - Application dependency graphs

6. **Cost Analysis**
   - Per-resource cost estimates
   - Cost optimization recommendations
   - Budget alerts
