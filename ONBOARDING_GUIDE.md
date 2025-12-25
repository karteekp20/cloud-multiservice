# Cloud Account Onboarding Guide

## Overview

This guide explains how customers onboard their AWS, Azure, or GCP accounts to get access to cloud resources through our platform.

## Phase 1: AWS Onboarding (✓ Implemented)

### Architecture

```
Customer AWS Account
  ├─ IAM Role (trusts your account)
  └─ Policies (defines what you can access)
       ↓
Your Service
  ├─ AssumeRole API call
  ├─ Get temporary credentials
  └─ Query customer resources
```

### Customer Onboarding Flow

#### Step 1: Request Onboarding

Customer calls:
```bash
curl -X POST http://localhost:8001/api/v1/accounts/onboard/aws \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My Production Account",
    "account_identifier": "john@company.com",
    "contact_email": "john@company.com",
    "aws_account_number": "123456789012"
  }'
```

Response:
```json
{
  "status": "pending",
  "account_id": "abc-123-def",
  "token": "onboard-token-xyz",
  "cloudformation_url": "https://console.aws.amazon.com/cloudformation/...",
  "cloudformation_template": "{...}",
  "instructions": "AWS Account Onboarding Instructions:...",
  "estimated_time_minutes": 5
}
```

#### Step 2: Deploy CloudFormation Template

Customer:
1. Clicks the CloudFormation URL
2. Reviews the template (shows what role will be created)
3. Clicks "Create Stack"
4. Waits 2-3 minutes for stack creation

The template creates:
- IAM Role named `OnboardingServiceRole`
- Trust relationship to your AWS account
- ReadOnly permissions to discover resources

#### Step 3: Verify & Discover

Once stack is created, call verification:

```bash
curl -X POST "http://localhost:8001/api/v1/accounts/verify/aws/abc-123-def?aws_account_number=123456789012&aws_role_arn=arn:aws:iam::123456789012:role/OnboardingServiceRole"
```

Response:
```json
{
  "status": "verified",
  "account_id": "abc-123-def",
  "message": "AWS account successfully onboarded",
  "resources_discovered": {
    "total_ec2_instances": 5,
    "total_s3_buckets": 3,
    "total_rds_databases": 1,
    "total_vpcs": 2,
    "discovered_at": "2024-12-19T22:30:00Z"
  }
}
```

### What We Discover

When you onboard an AWS account, we automatically discover:

**Compute:**
- EC2 instances (type, state, IPs, launch time)
- VPCs and subnets
- Security groups
- Load balancers (future)

**Storage:**
- S3 buckets (name, creation date)
- EBS volumes (future)
- EFS mounts (future)

**Database:**
- RDS instances (engine, class, status)
- DynamoDB tables (future)
- ElastiCache clusters (future)

**Other:**
- CloudTrail events
- IAM roles and policies
- Lambda functions (future)

### API Endpoints

#### Onboarding

```
POST /api/v1/accounts/onboard/aws
```

Request:
```json
{
  "account_name": "string",
  "account_identifier": "string",
  "contact_email": "email@example.com",
  "aws_account_number": "123456789012",
  "aws_role_name": "OnboardingServiceRole (optional)"
}
```

Response: CloudFormation template + instructions

#### Verification

```
POST /api/v1/accounts/verify/aws/{account_id}
  ?aws_account_number=123456789012
  &aws_role_arn=arn:aws:iam::123456789012:role/OnboardingServiceRole
  &external_id=optional-security-feature
```

#### List Accounts

```
GET /api/v1/accounts/?skip=0&limit=10
```

#### Get Account Details

```
GET /api/v1/accounts/{account_id}
```

#### Get Discovered Resources

```
GET /api/v1/accounts/{account_id}/resources
```

#### Get Onboarding Status

```
GET /api/v1/accounts/{account_id}/status
```

## Phase 2: Azure Onboarding (Planned)

### Architecture

Customer registers your app in their Azure AD tenant → Admin grants permissions → OAuth token → Access their resources

### Flow (High-level)

1. Customer clicks "Connect Azure Account"
2. Redirected to Azure login
3. Admin signs in and grants permissions
4. Redirected back with code
5. We exchange code for token
6. Use token to query Azure Resource Manager
7. Discover resources

### Endpoints (To Implement)

```
POST /api/v1/accounts/onboard/azure
POST /api/v1/accounts/verify/azure/{account_id}
GET /api/v1/accounts/{account_id}/azure/oauth-url
```

## Phase 3: GCP Onboarding (Planned)

### Architecture

Customer creates service account → Grants impersonation permission → We impersonate to access resources

### Flow (High-level)

1. Customer creates service account in GCP
2. Grants your service account permission
3. Your service assumes the role
4. Access their resources

### Endpoints (To Implement)

```
POST /api/v1/accounts/onboard/gcp
POST /api/v1/accounts/verify/gcp/{account_id}
```

## Database Models

### CloudAccount
```python
{
  "id": "uuid",
  "provider": "aws|azure|gcp",
  "status": "pending|in_progress|completed|failed|expired",
  "name": "Account display name",
  "account_identifier": "email/ID",
  "contact_email": "contact@company.com",
  "aws_account_number": "123456789012 (AWS only)",
  "aws_role_arn": "arn:aws:iam::...role/... (AWS only)",
  "azure_tenant_id": "uuid (Azure only)",
  "gcp_project_id": "project-123 (GCP only)",
  "resources_discovered": {"ec2": 5, "s3": 3, ...},
  "is_active": true,
  "is_verified": false,
  "created_at": "2024-12-19T...",
  "onboarded_at": "2024-12-19T...",
  "expires_at": "2025-12-19T..."
}
```

### OnboardingToken
```python
{
  "id": "uuid",
  "account_id": "uuid",
  "token": "random-token",
  "provider": "aws|azure|gcp",
  "status": "pending|completed",
  "onboarding_url": "https://...",
  "created_at": "2024-12-19T...",
  "expires_at": "2024-12-26T..." (7 days)
}
```

### DiscoveredResource
```python
{
  "id": "uuid",
  "account_id": "uuid",
  "resource_type": "ec2_instance|s3_bucket|rds_database|...",
  "resource_id": "i-1234567890abcdef0",
  "resource_name": "my-instance",
  "provider": "aws|azure|gcp",
  "region": "us-east-1",
  "metadata": {...},
  "discovered_at": "2024-12-19T..."
}
```

## Security Considerations

### ✓ Best Practices Implemented

1. **Temporary Credentials Only**
   - AssumeRole returns 1-hour temporary credentials
   - No long-lived access keys stored

2. **Audit Trail**
   - CloudTrail logs all our API calls in customer account
   - Shows exactly what we accessed and when

3. **Fine-Grained Permissions**
   - Customer defines exactly what we can access
   - We request only ReadOnly by default

4. **External ID (Optional)**
   - Additional security feature
   - Prevents confused deputy problem

5. **Request Signing**
   - AWS SDK signs all requests with customer credentials
   - Cannot be intercepted or replayed

### Encryption

- Sensitive data (secrets) encrypted at rest
- TLS for all in-transit communication
- Credentials never logged or exposed

### Validation

- Account number format validation (12 digits)
- Email validation
- ARN format validation
- Token expiration checking

### Rate Limiting

- Implement rate limits on onboarding endpoint
- Prevent brute force verification attempts
- Monitor unusual activity

## Testing

### Unit Tests

```bash
cd account-service
pytest tests/unit/test_aws_service.py -v
pytest tests/unit/test_account_repository.py -v
pytest tests/unit/test_schemas.py -v
```

### Integration Tests

```bash
pytest tests/integration/test_onboarding_flow.py -v
pytest tests/integration/test_resource_discovery.py -v
```

### Manual Testing

```bash
# 1. Start service
docker-compose up account-service

# 2. Onboard AWS account
curl -X POST http://localhost:8001/api/v1/accounts/onboard/aws \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Test Account",
    "account_identifier": "test@example.com",
    "contact_email": "test@example.com",
    "aws_account_number": "123456789012"
  }'

# 3. Verify account (after CloudFormation stack created)
curl -X POST "http://localhost:8001/api/v1/accounts/verify/aws/account-id?aws_account_number=123456789012&aws_role_arn=arn:aws:iam::123456789012:role/OnboardingServiceRole"

# 4. List accounts
curl http://localhost:8001/api/v1/accounts/

# 5. Get account resources
curl http://localhost:8001/api/v1/accounts/account-id/resources
```

## Error Handling

### Common Errors

**Invalid AWS Account Number**
```
Status: 400
{
  "detail": "AWS account number must be 12 digits"
}
```

**Role Not Found**
```
Status: 400
{
  "detail": "Could not assume role. Check ARN and trust relationship."
}
```

**Permissions Denied**
```
Status: 403
{
  "detail": "AssumeRole succeeded but insufficient permissions to discover resources"
}
```

**Token Expired**
```
Status: 401
{
  "detail": "Onboarding token has expired. Request a new token."
}
```

## Configuration

### Environment Variables

Create `.env` file in account-service:

```
ENVIRONMENT=development
DEBUG=true

# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/cloud_db
DATABASE_POOL_SIZE=20
DATABASE_ECHO=false

# Redis
REDIS_URL=redis://localhost:6379/0

# AWS (your service account)
AWS_ACCOUNT_ID=123456789012
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE
AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY

# Encryption
ENCRYPTION_KEY=your-secret-encryption-key

# Observability
LOG_LEVEL=INFO
LOG_FORMAT=json
```

## Monitoring & Logging

### Structured Logs

All operations logged with:
- Timestamp
- Log level
- Service name
- Correlation ID
- Relevant metadata

Example:
```json
{
  "timestamp": "2024-12-19T22:30:00Z",
  "level": "INFO",
  "logger": "app.services.aws_service",
  "message": "Successfully assumed customer role",
  "correlation_id": "abc-123",
  "customer_account": "123456789012",
  "expires_at": "2024-12-19T23:30:00Z"
}
```

### Metrics to Track

- Onboarding success rate
- Average time to discover resources
- API response times
- Error rates by type
- Number of discovered resources

## Troubleshooting

### "AssumeRole failed"

**Causes:**
- Role doesn't exist
- Wrong AWS account number
- Trust relationship not set
- CloudFormation stack failed

**Solution:**
1. Check role exists: `aws iam get-role --role-name OnboardingServiceRole`
2. Check trust policy: `aws iam get-role --role-name OnboardingServiceRole --query Role.AssumeRolePolicyDocument`
3. Verify stack creation: AWS CloudFormation console
4. Check external ID if provided

### "Insufficient permissions"

**Causes:**
- Policies not attached to role
- Policy too restrictive
- Service not supported in region

**Solution:**
1. Attach ReadOnly policy: `aws iam attach-role-policy --role-name OnboardingServiceRole --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess`
2. Check policies: `aws iam list-attached-role-policies --role-name OnboardingServiceRole`

### Slow resource discovery

**Causes:**
- Large number of resources
- Network latency
- API rate limiting

**Solution:**
1. Implement pagination
2. Run discovery asynchronously
3. Add caching for frequently accessed resources
4. Optimize API queries (filters, projections)

## Next Steps

1. **Implement Database Persistence** - Save accounts and resources to PostgreSQL
2. **Add Async Tasks** - Run discovery in background (Celery or Kafka)
3. **Implement Azure Onboarding** - OAuth 2.0 flow
4. **Implement GCP Onboarding** - Service account impersonation
5. **Add Event Notifications** - Notify users when resources discovered
6. **Build Web UI** - User-friendly onboarding wizard
7. **Add Compliance Checks** - Security, encryption, compliance scanning
8. **Implement Webhooks** - Alert customers of resource changes

## References

- [AWS AssumeRole](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [CloudFormation](https://docs.aws.amazon.com/cloudformation/)
- [Azure OAuth 2.0](https://learn.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-auth-code-flow)
- [GCP Service Accounts](https://cloud.google.com/iam/docs/service-accounts)
