# Cloud Account Onboarding - Analysis & Comparison

## Overview

Three main approaches to get programmatic access to customer cloud resources:

## 1. AWS: Cross-Account IAM Role (★ RECOMMENDED)

### Approach
Customer creates an IAM role in their AWS account that **trusts** your account. You assume this role via STS.

### Flow
```
Client Creates:
  1. IAM Role in their account (e.g., "OnboardingServiceRole")
  2. Trust relationship → trusts your account ID
  3. Attach policies (S3, EC2, etc. - what you need)

You (Onboarding Service):
  1. Call sts:AssumeRole with their role ARN
  2. Get temporary credentials (AccessKeyId, SecretAccessKey, SessionToken)
  3. Use credentials for 1 hour (configurable, default 3600s)
  4. Query their resources (describe instances, list buckets, etc.)
```

### Pros ✓
- **Zero long-lived credentials** - Only temporary credentials
- **Audit trail** - CloudTrail shows exactly what your service accessed
- **Fine-grained control** - Customer defines exact permissions
- **Auto-expiring** - Credentials expire (default 1 hour)
- **Rotate-friendly** - Easy to refresh
- **Industry standard** - Most common enterprise approach

### Cons ✗
- **Manual setup** - Customer must create role manually (or we provide CloudFormation template)
- **CloudFormation dependency** - Best with automation template

### Risk Level: **LOW** ✓

---

## 2. Azure: Service Principal (Multi-Tenant App)

### Approach
Customer grants your Azure AD app permission in their tenant via OAuth 2.0 admin consent.

### Flow
```
Setup (One-time):
  1. You register app in YOUR Azure tenant
  2. Define permissions (Graph API, Azure Resource Manager)
  3. Create app secret or certificate

Client Onboarding:
  1. Click OAuth consent link in your app
  2. Admin clicks "Accept" to grant permissions
  3. You get tenant ID from redirect
  4. You store: tenant_id, client_id (app_id), client_secret

Access Resources:
  1. Call Microsoft Identity Platform for token
  2. Use access token to query Azure Resource Manager API
  3. List subscriptions, resource groups, VMs, etc.
```

### Pros ✓
- **Modern OAuth flow** - Industry standard
- **Admin consent model** - Transparent to customer
- **Fine-grained permissions** - Define exact Azure permissions needed
- **Multi-tenant** - One app serves many customers

### Cons ✗
- **More complex setup** - OAuth redirect flow
- **Azure AD dependency** - Must support AAD integration
- **Longer implementation** - More moving parts
- **Token management** - Refresh tokens, expiration handling

### Risk Level: **MEDIUM** ⚠️

---

## 3. GCP: Service Account Impersonation (Workload Identity)

### Approach
Customer creates service account in their GCP project and grants you permission to impersonate it.

### Flow
```
Customer Setup:
  1. Create service account in their GCP project
  2. Grant it required permissions (Compute, Storage, etc.)
  3. Add your service account as member with role "Service Account Token Creator"

Your Service:
  1. Call iam.generateAccessToken on their service account
  2. Get access token valid for 1 hour
  3. Use token to query GCP APIs
```

### Pros ✓
- **Clean permission model** - Impersonation is explicit
- **Audit friendly** - Clear who did what
- **Scoped credentials** - Limited to customer's project

### Cons ✗
- **Requires GCP expertise** - Not as widely used
- **Service account setup** - Customer must create and configure
- **Complex IAM** - GCP IAM can be hard to explain
- **Python SDK required** - Less REST-friendly than others

### Risk Level: **MEDIUM-HIGH** ⚠️

---

## Recommendation: **AWS Cross-Account Role** (Go First)

### Why?
1. **Simplest security model** - Temporary credentials by design
2. **Fastest to implement** - Fewest moving parts
3. **Easiest customer onboarding** - Provide CloudFormation template, they click deploy
4. **Most common** - Enterprises already familiar with it
5. **Best audit trail** - CloudTrail integration
6. **Least operational risk** - Well-established pattern

### Implementation Order
1. **AWS** (v1) - Core implementation
2. **Azure** (v2) - OAuth integration
3. **GCP** (v3) - Advanced implementation

---

## Architecture: AWS Cross-Account Role

```
┌─────────────────────────────────────────────────────────┐
│         Customer AWS Account                             │
│  ┌─────────────────────────────────────────────────────┐│
│  │ IAM Role: "OnboardingServiceRole"                   ││
│  │ • Trust: arn:aws:iam::YOUR_ACCOUNT:root            ││
│  │ • Policies: ReadOnly for resources                  ││
│  │ • ARN: arn:aws:iam::CUSTOMER_ACCOUNT:role/Onboarding││
│  └─────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────┘
                        ↑
                   AssumeRole STS
                        ↓
┌─────────────────────────────────────────────────────────┐
│      Your AWS Account (Onboarding Service)               │
│  ┌─────────────────────────────────────────────────────┐│
│  │ Account Service (FastAPI)                           ││
│  │ 1. Get onboard request with customer account ID    ││
│  │ 2. Call sts:AssumeRole(customer_role_arn)          ││
│  │ 3. Get temporary credentials                        ││
│  │ 4. Use credentials to:                              ││
│  │    - Describe EC2 instances                         ││
│  │    - List S3 buckets                                ││
│  │    - Query CloudTrail events                        ││
│  │ 5. Store customer data in PostgreSQL                ││
│  │ 6. Return to client                                 ││
│  └─────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────┘
```

---

## Data Model

```python
class CloudAccountOnboarding:
    provider: str              # "aws", "azure", "gcp"
    status: str                # "pending", "onboarded", "failed"
    account_id: str            # Customer account ID (email, AWS ID, etc.)
    
    # AWS-specific
    aws_account_number: str    # 123456789012
    aws_role_arn: str          # arn:aws:iam::123456789012:role/OnboardingServiceRole
    aws_role_name: str         # OnboardingServiceRole
    
    # Azure-specific
    azure_tenant_id: str       # UUID
    azure_client_id: str       # UUID (app ID)
    azure_client_secret: str   # Encrypted
    
    # GCP-specific
    gcp_project_id: str        # my-project
    gcp_service_account: str   # sa@my-project.iam.gserviceaccount.com
    
    # Common
    resources_discovered: dict # What we found
    discovered_at: datetime
    expires_at: datetime
    created_at: datetime
```

---

## Implementation Steps

### Phase 1: Account Service Enhancement
1. Add CloudAccount database model for each provider
2. Implement onboarding endpoints
3. Add validation

### Phase 2: AWS Integration
1. Add boto3 for AWS SDK
2. Implement AssumeRole flow
3. Add resource discovery (EC2, S3, IAM)
4. Add CloudFormation template generation

### Phase 3: Testing & Security
1. Unit tests
2. Integration tests
3. Security audit
4. Add rate limiting

---

## Security Checklist

- [ ] Never store long-lived credentials
- [ ] Use temporary credentials only
- [ ] Encrypt sensitive data (secrets) at rest
- [ ] Validate customer identity before onboarding
- [ ] Log all access attempts
- [ ] Implement request signing (AWS SigV4)
- [ ] Use separate AWS IAM user for service
- [ ] Monitor CloudTrail for suspicious activity
- [ ] Implement credential rotation
- [ ] Add rate limiting on onboarding endpoint

---

## Next: Implementation

We'll implement AWS Cross-Account Role approach:

1. Enhance Account Service with onboarding models
2. Add AWS SDK (boto3)
3. Implement onboarding endpoint
4. Add resource discovery
5. Generate CloudFormation template
6. Test end-to-end

Ready to code? 🚀
