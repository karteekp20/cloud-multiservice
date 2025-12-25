# Account Verification - Architecture & Implementation Details

## Complete Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        VERIFICATION FLOW                             │
└─────────────────────────────────────────────────────────────────────┘

PHASE 1: INITIATION
───────────────────────────────────────────────────────────────────────
Customer Request
  └──> POST /api/v1/onboarding/aws/initiate
       ├─ account_name
       ├─ account_identifier
       ├─ contact_email
       └─ aws_account_number
         │
         ▼
Backend Processing
  ├─ Generate UUIDs
  │  ├─ onboarding_token (unique per account)
  │  ├─ external_id (for IAM trust)
  │  └─ account_id (temporary)
  │
  ├─ Generate CloudFormation Template
  │  ├─ IAM Role definition
  │  ├─ Trust policy (includes external_id)
  │  └─ ReadOnlyAccess managed policy
  │
  ├─ Generate CloudFormation URL
  │  └─ console.aws.amazon.com/cloudformation/...
  │
  └─ Save to Database
     └─ CloudAccount(
        id=auto,
        onboarding_status=INITIATED,
        onboarding_token=token,
        external_id=ext_id,
        provider_config={aws_role_name}
     )
         │
         ▼
Response to Customer
  ├─ onboarding_token (SAVE THIS!)
  ├─ external_id
  ├─ cloudformation_url (CLICK THIS!)
  ├─ cloudformation_template (JSON)
  └─ instructions


PHASE 2: AWS SETUP
───────────────────────────────────────────────────────────────────────
Customer's AWS Account
  ├─ Click CloudFormation URL
  ├─ Review IAM role template
  ├─ Adjust parameters (optional)
  └─ Create stack
     │
     ▼
  AWS CloudFormation
     ├─ Parse template
     ├─ Create IAM role: "OnboardingServiceRole"
     ├─ Configure trust policy
     │  └─ Principal: backend AWS account
     │     Condition: sts:ExternalId == ext_id
     ├─ Attach ReadOnlyAccess policy
     └─ Output: RoleArn
        └─ arn:aws:iam::CUSTOMER_ACCOUNT:role/OnboardingServiceRole
           │
           ▼
Customer
  └─ Copy Role ARN from CloudFormation Outputs


PHASE 3: VERIFICATION
───────────────────────────────────────────────────────────────────────
Customer Request
  └──> POST /api/v1/onboarding/aws/verify/{onboarding_token}
       └─ Body:
          ├─ aws_role_arn: "arn:aws:iam::123456789012:role/..."
          └─ external_id: "..." (optional, looked up from DB)
            │
            ▼
Backend Processing Step 1: Token Lookup
  ├─ SELECT CloudAccount WHERE onboarding_token = ?
  ├─ Found: account record from Phase 1
  │  ├─ id: 1
  │  ├─ external_account_id: "123456789012"
  │  ├─ external_id: "b2c3d4e5-..."
  │  └─ onboarding_status: "INITIATED"
  │
  └─ If not found:
     └─ Return 404: "Account not found. Invalid or expired token."
            │
            ▼
Backend Processing Step 2: Role Assumption Test
  ├─ Extract role name from ARN
  │  └─ "OnboardingServiceRole"
  │
  ├─ Call AWS STS AssumeRole
  │  ├─ RoleArn: "arn:aws:iam::123456789012:role/..."
  │  ├─ RoleSessionName: "OnboardingService"
  │  ├─ DurationSeconds: 3600
  │  └─ ExternalId: "b2c3d4e5-..." (from DB)
  │
  ├─ Success: Get temporary credentials
  │  ├─ AccessKeyId
  │  ├─ SecretAccessKey
  │  └─ SessionToken
  │
  └─ Failure: Return 400
     └─ "Failed to assume role: ..."
            │
            ▼
Backend Processing Step 3: Resource Discovery
  ├─ Create AWS clients with assumed role credentials
  │  ├─ EC2 client
  │  ├─ S3 client
  │  ├─ RDS client
  │  └─ VPC client
  │
  ├─ Discover EC2 instances
  │  └─ List instances, extract metadata
  │
  ├─ Discover S3 buckets
  │  └─ List buckets, extract metadata
  │
  ├─ Discover RDS databases
  │  └─ List databases, extract metadata
  │
  └─ Discover VPCs
     └─ List VPCs, extract metadata
            │
            ▼
Backend Processing Step 4: Database Update ← KEY CHANGE
  ├─ Update CloudAccount record:
  │  ├─ onboarding_status = "VERIFIED"
  │  ├─ role_arn = "arn:aws:iam::123456789012:role/..."
  │  ├─ verified_at = NOW()
  │  ├─ last_resource_sync = NOW()
  │  ├─ resource_sync_status = "completed"
  │  └─ resources_count = 11 (total discovered)
  │
  ├─ Create OnboardingStatus audit record:
  │  ├─ cloud_account_id = 1
  │  ├─ status = "VERIFIED"
  │  ├─ status_message = "AWS account successfully verified"
  │  └─ details = {
  │     "total_ec2_instances": 5,
  │     "total_s3_buckets": 3,
  │     "total_rds_databases": 2,
  │     "total_vpcs": 1,
  │     "discovered_at": "2025-12-21T10:30:00Z"
  │  }
  │
  └─ Commit transaction
     └─ If error: ROLLBACK entire transaction
            │
            ▼
Response to Customer
  ├─ status: "verified"
  ├─ account_id: "1"
  ├─ message: "AWS account successfully verified"
  └─ resources_discovered:
     ├─ total_ec2_instances: 5
     ├─ total_s3_buckets: 3
     ├─ total_rds_databases: 2
     ├─ total_vpcs: 1
     └─ discovered_at: "2025-12-21T10:30:00Z"


PHASE 4: READY FOR USE
───────────────────────────────────────────────────────────────────────
Account Status
  └─ Database CloudAccount record:
     ├─ id: 1
     ├─ onboarding_status: "VERIFIED"
     ├─ role_arn: "arn:aws:iam::123456789012:role/..."
     ├─ verified_at: "2025-12-21T10:30:00Z"
     ├─ resources_count: 11
     └─ External ID stored for future AssumeRole calls

Available for:
  ├─ Resource discovery API calls
  ├─ Resource metadata queries
  ├─ Cost analysis
  └─ Compliance scanning
```

## Code-Level Architecture

### 1. Entry Point: Verification Endpoint

**File**: `src/app/routes/onboarding.py`

```python
@router.post("/{provider}/verify/{onboarding_token}")
async def verify_account_by_token(
    provider: str,
    onboarding_token: str,
    verify_req: VerificationRequest
):
    """
    Main verification endpoint.
    1. Look up account by token
    2. Call strategy.verify_account()
    3. Return response
    """
```

### 2. Strategy Implementation

**File**: `src/app/services/aws_onboarding_strategy.py`

```python
async def verify_account(self, ...):
    """
    Main verification logic.
    1. Extract role name from ARN
    2. Test role assumption
    3. Discover resources
    4. Update database ← NEW
    5. Create audit record ← NEW
    6. Return response
    """
    
    # Step 1: Test role assumption
    assumed_credentials = self._assume_customer_role(...)
    
    # Step 2: Discover resources
    resources = await self.discover_resources(...)
    
    # Step 3: Update database ← NEW CODE
    async with async_session() as session:
        # Find account
        cloud_account = session.query(CloudAccount).where(...)
        
        # Update status
        cloud_account.onboarding_status = OnboardingState.VERIFIED
        cloud_account.role_arn = aws_role_arn
        cloud_account.verified_at = datetime.utcnow()
        cloud_account.resources_count = total
        
        # Create audit record
        status_record = OnboardingStatus(...)
        
        # Commit atomically
        session.commit()
    
    # Step 4: Return response
    return VerificationResponse(
        status="verified",
        account_id=account_id,
        message="AWS account successfully verified",
        resources_discovered=resources["summary"]
    )
```

### 3. Database Tables

```sql
-- CloudAccount Table
CREATE TABLE cloud_accounts (
    id INT PRIMARY KEY,
    account_name VARCHAR(255),
    account_identifier VARCHAR(255),
    contact_email VARCHAR(255),
    provider ENUM('aws', 'azure', 'gcp'),
    external_account_id VARCHAR(255),
    onboarding_status ENUM('initiated', 'pending_verification', 'verified', ...),
    onboarding_token VARCHAR(255) UNIQUE,  -- For token lookup
    external_id VARCHAR(255),               -- For IAM trust
    
    -- NEW: Verification fields
    role_arn VARCHAR(255),                  -- Stored after verification
    verified_at TIMESTAMP,                  -- Verification timestamp
    last_resource_sync TIMESTAMP,           -- Resource discovery time
    resource_sync_status VARCHAR(50),       -- "completed", "pending", etc.
    resources_count INT,                    -- Total discovered resources
    
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    ...
);

-- OnboardingStatus Table
CREATE TABLE onboarding_statuses (
    id INT PRIMARY KEY,
    cloud_account_id INT FOREIGN KEY,
    status ENUM(...),
    status_message VARCHAR(1000),
    details JSON,  -- Resource summary stored here
    created_at TIMESTAMP
);
```

## Error Handling Flow

```
verify_account()
├─ If token not found:
│  └─ Raise VerificationError
│     └─ HTTP 404
│
├─ If role assumption fails:
│  └─ Raise RoleAssumptionError
│     └─ HTTP 400 + AWS error details
│
├─ If resource discovery fails:
│  └─ Raise ResourceDiscoveryError
│     └─ HTTP 400 + details
│
└─ If database update fails:
   ├─ Rollback transaction
   └─ Raise VerificationError
      └─ HTTP 500 + rollback message
```

## Security Model

### Trust Chain

```
Customer's AWS Account
└─ IAM Role: "OnboardingServiceRole"
   ├─ Trust Policy: Principal = Backend AWS Account
   ├─ Trust Condition: sts:ExternalId = "b2c3d4e5-..."
   └─ Permissions: ReadOnlyAccess (AWS managed policy)
      │
      ▼
Backend AWS Account
└─ User/Role with sts:AssumeRole permission
   └─ Can assume role with ExternalId condition
      ├─ Gets temporary credentials (1 hour)
      └─ Can call AWS APIs as customer
         └─ Discover EC2, S3, RDS, VPCs
```

### Defense Layers

1. **Token Uniqueness**: Each account gets unique onboarding_token
2. **External ID**: Prevents confused deputy attack (AWS best practice)
3. **Time Limitation**: Assumed role valid for 1 hour only
4. **Read-Only Access**: Limited to discovery operations
5. **Audit Trail**: All verifications logged in OnboardingStatus
6. **Atomic Updates**: DB transaction fails safely

## Interaction Diagram

```
Customer         Onboarding Router    AWS Strategy     Database
   │                   │                   │              │
   │──Verify req──────>│                   │              │
   │                   │                   │              │
   │                   │─Look up token────────────────────>│
   │                   │<────Account found────────────────│
   │                   │                   │              │
   │                   │──Assume role──────────────────>AWS
   │                   │<─Temp credentials────────────────│
   │                   │                   │              │
   │                   │──Discover EC2────────────────>AWS
   │                   │──Discover S3─────────────────>AWS
   │                   │──Discover RDS────────────────>AWS
   │                   │─<All resources───────────────────│
   │                   │                   │              │
   │                   │──Update status────────────────────>│
   │                   │──Create audit─────────────────────>│
   │                   │<─Success──────────────────────────│
   │                   │                   │              │
   │<─Success response─│                   │              │
```

## Data Flow

### Input to Verification Endpoint

```json
{
  "provider": "aws",
  "onboarding_token": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
  "body": {
    "aws_role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole",
    "external_id": "b2c3d4e5-f6g7-48h9-i0j1-k2l3m4n5o6p7"
  }
}
```

### Database Query for Token Lookup

```python
stmt = select(CloudAccount).where(
    CloudAccount.onboarding_token == onboarding_token
)
result = await session.execute(stmt)
cloud_account = result.scalar_one_or_none()
```

### Database Update on Verification

```python
cloud_account.onboarding_status = OnboardingState.VERIFIED
cloud_account.role_arn = aws_role_arn
cloud_account.verified_at = datetime.utcnow()
cloud_account.last_resource_sync = datetime.utcnow()
cloud_account.resource_sync_status = "completed"
cloud_account.resources_count = sum([
    len(resources["ec2_instances"]),
    len(resources["s3_buckets"]),
    len(resources["rds_databases"]),
    len(resources["vpcs"])
])
session.add(cloud_account)
await session.commit()
```

### Response to Customer

```json
{
  "status": "verified",
  "account_id": "1",
  "message": "AWS account successfully verified",
  "resources_discovered": {
    "total_ec2_instances": 5,
    "total_s3_buckets": 3,
    "total_rds_databases": 2,
    "total_vpcs": 1,
    "discovered_at": "2025-12-21T10:30:00Z"
  }
}
```

## Class Diagram

```
VerificationRequest
├─ aws_role_arn: str
└─ external_id: Optional[str]

AwsOnboardingStrategy (implements CloudOnboardingStrategy)
├─ async verify_account(...)
├─ async discover_resources(...)
├─ _assume_customer_role(...)
└─ _discover_ec2_instances(...)
   _discover_s3_buckets(...)
   _discover_rds_databases(...)
   _discover_vpcs(...)

CloudAccount (SQLModel)
├─ id: int
├─ onboarding_token: str
├─ external_id: str
├─ onboarding_status: OnboardingState
├─ role_arn: str (NEW)
├─ verified_at: datetime (NEW)
├─ resources_count: int (NEW)
└─ ...

OnboardingStatus (SQLModel)
├─ id: int
├─ cloud_account_id: int
├─ status: OnboardingState
├─ status_message: str
└─ details: dict
```

---

This architecture ensures:
✅ Secure token-based account lookup
✅ Verified AWS access via role assumption
✅ Complete resource discovery
✅ Persistent state in database
✅ Atomic transactions with rollback
✅ Comprehensive audit trail
