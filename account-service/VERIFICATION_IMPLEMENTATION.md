# Account Verification Implementation Guide

## Overview
This document describes the account verification implementation that completes the CloudFormation setup flow. After customers create the IAM role via CloudFormation, they call the verification endpoint to confirm access and discover resources.

## Architecture Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                      Onboarding Process                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. INITIATE (POST /api/v1/onboarding/aws/initiate)           │
│     ├─ Customer provides AWS account number                    │
│     ├─ Backend generates:                                      │
│     │  ├─ onboarding_token (unique per account)               │
│     │  ├─ external_id (for role trust)                        │
│     │  └─ CloudFormation template URL                         │
│     └─ Account saved to DB with status: INITIATED             │
│                                                                 │
│  2. CLOUDFORMATION (Customer's AWS Account)                    │
│     ├─ Click CloudFormation URL                                │
│     ├─ Review IAM role with ReadOnlyAccess                    │
│     ├─ Create stack                                            │
│     └─ Get Role ARN from outputs                              │
│                                                                 │
│  3. VERIFY (POST /api/v1/onboarding/aws/verify/{token})       │
│     ├─ Customer provides Role ARN from CloudFormation         │
│     ├─ Backend:                                                │
│     │  ├─ Look up account by onboarding_token                │
│     │  ├─ Test AssumeRole to verify access                    │
│     │  ├─ Discover resources (EC2, S3, RDS, VPCs)            │
│     │  └─ Update database:                                     │
│     │     ├─ Status: VERIFIED                                  │
│     │     ├─ Store role_arn                                    │
│     │     └─ Store discovered resources count                 │
│     └─ Return verification success with resources             │
│                                                                 │
│  4. ACTIVE (Status Change)                                     │
│     └─ Account ready for resource discovery/monitoring        │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## Endpoints

### 1. Initiate Onboarding
**Endpoint**: `POST /api/v1/onboarding/aws/initiate`

**Request**:
```json
{
  "account_name": "Production AWS Account",
  "account_identifier": "prod-aws-001",
  "contact_email": "admin@company.com",
  "aws_account_number": "123456789012",
  "aws_role_name": "OnboardingServiceRole"
}
```

**Response**:
```json
{
  "status": "pending",
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "AWS account onboarding initiated",
  "token": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
  "cloudformation_url": "https://console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks/quickcreate?stackName=OnboardingServiceRole",
  "cloudformation_template": "{ ... JSON template ... }",
  "instructions": "AWS Account Onboarding Instructions: ...",
  "onboarding_token": "a1b2c3d4-e5f6-47g8-h9i0-j1k2l3m4n5o6",
  "external_id": "b2c3d4e5-f6g7-48h9-i0j1-k2l3m4n5o6p7",
  "estimated_time_minutes": 5
}
```

### 2. Verify Account (Primary - By Token)
**Endpoint**: `POST /api/v1/onboarding/aws/verify/{onboarding_token}`

**Purpose**: Main verification endpoint called by customers after CloudFormation stack creation.

**Request**:
```json
{
  "aws_role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole",
  "external_id": "b2c3d4e5-f6g7-48h9-i0j1-k2l3m4n5o6p7"
}
```

**Response** (Success):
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

**Response** (Token Not Found):
```json
{
  "detail": "Account not found. Invalid or expired token."
}
```

**Response** (Verification Failed):
```json
{
  "error": "ROLE_ASSUMPTION_FAILED",
  "message": "Failed to assume role: User: arn:aws:iam::111111111111:user/backend is not authorized to perform: sts:AssumeRole",
  "provider": "aws"
}
```

### 3. Verify Account (Alternative - By Account ID)
**Endpoint**: `POST /api/v1/onboarding/aws/verify/{account_id}`

**Purpose**: Alternative endpoint for direct verification using account ID.

**Request**:
```json
{
  "aws_account_number": "123456789012",
  "aws_role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole",
  "external_id": "b2c3d4e5-f6g7-48h9-i0j1-k2l3m4n5o6p7"
}
```

## Database Changes on Verification

When verification succeeds, the following changes are made to the `CloudAccount` record:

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
```

An `OnboardingStatus` audit record is also created:

```python
status_record = OnboardingStatus(
    cloud_account_id=cloud_account.id,
    status=OnboardingState.VERIFIED,
    status_message="AWS account successfully verified",
    details=resources.get("summary", {})
)
```

## Key Implementation Details

### 1. Token-Based Lookup
The primary verification endpoint uses `onboarding_token` to look up the account:
```python
stmt = select(CloudAccount).where(
    CloudAccount.onboarding_token == onboarding_token
)
```

This ensures that:
- Customers can't verify someone else's account (token is unique)
- Verification is idempotent (same token always finds same account)
- Tokens can be rotated or expired in future

### 2. Role Assumption Test
Before marking account as verified, we test AWS role assumption:
```python
assumed_credentials = self._assume_customer_role(
    aws_account_number,
    role_name,
    external_id
)
```

This verifies:
- The role exists in the customer's AWS account
- The trust relationship is correctly configured
- Our backend service account can assume the role
- The external_id matches (security check)

### 3. Resource Discovery
During verification, we discover resources using the assumed role credentials:
- EC2 instances with metadata (type, state, IPs, launch time)
- S3 buckets with creation dates
- RDS databases with engine, class, status
- VPCs with CIDR blocks

### 4. Atomic Database Update
Verification and database update are atomic:
```python
async with async_session() as session:
    # Find account
    # Update status
    # Create audit record
    # Commit all together
```

If database update fails after successful verification, we raise `VerificationError` to signal the issue.

## Error Handling

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| Account not found | Invalid or expired token | Initiate onboarding again |
| Missing aws_role_arn | Customer didn't provide role ARN | Get ARN from CloudFormation outputs |
| Role assumption failed | IAM trust relationship not configured | Re-create CloudFormation stack |
| Role assumption failed | External ID mismatch | Use exact external_id from onboarding response |
| Access denied | Role doesn't have ReadOnlyAccess policy | Verify CloudFormation template was used |

## Testing the Flow

### Step 1: Initiate Onboarding
```bash
curl -X POST http://localhost:8001/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Test AWS Account",
    "account_identifier": "test-001",
    "contact_email": "test@example.com",
    "aws_account_number": "123456789012"
  }'
```

Response includes `onboarding_token` and CloudFormation URL.

### Step 2: Create CloudFormation Stack
Click the CloudFormation URL and create the stack in your AWS account.

### Step 3: Get Role ARN
From CloudFormation stack outputs, copy the RoleArn value.

### Step 4: Call Verification Endpoint
```bash
curl -X POST http://localhost:8001/api/v1/onboarding/aws/verify/{onboarding_token} \
  -H "Content-Type: application/json" \
  -d '{
    "aws_role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole",
    "external_id": "{external_id_from_step_1}"
  }'
```

### Step 5: Verify Success
Check response for:
- `status: "verified"`
- Resources discovered counts
- `verified_at` timestamp in database

## Database State Transitions

```
INITIATED
    ↓
    (CloudFormation created)
    ↓
VERIFIED ← (verification succeeds)
    ↓
ACTIVE (after resource sync)
    ↓
REVOKED (if access removed)
```

## Future Enhancements

1. **Retry Logic**: Add configurable retry for role assumption with backoff
2. **Token Expiration**: Implement time-based token expiration (e.g., 24 hours)
3. **Partial Discovery**: Handle cases where some resources fail to discover
4. **Provider-Specific Config**: Store provider credentials securely for future API calls
5. **Webhook Notifications**: Notify customer when verification completes
6. **Resource Tagging**: Tag discovered resources with account_id for tracking

## Security Considerations

1. **External ID**: Always use external_id in trust relationship (defense against confused deputy)
2. **Read-Only Access**: CloudFormation template grants only ReadOnlyAccess
3. **Token Security**: Treat onboarding_token as sensitive (don't log full value)
4. **Session Duration**: AssumeRole sessions limited to 1 hour
5. **Audit Logging**: All verifications logged in OnboardingStatus table
