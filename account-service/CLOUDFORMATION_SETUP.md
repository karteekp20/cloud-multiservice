# CloudFormation URL Generation & S3 Integration

## Overview

The AWS onboarding flow has been enhanced to automatically upload CloudFormation templates to S3 and generate AWS CloudFormation quick-create URLs. This eliminates the need for manual template management and provides customers with a seamless onboarding experience.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                    AWS Account Onboarding Flow                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  1. Customer initiates onboarding:                                   │
│     POST /api/v1/onboarding/aws/initiate                             │
│                                                                       │
│  2. Service generates CloudFormation template (JSON)                 │
│                                                                       │
│  3. Template is uploaded to S3:                                      │
│     s3://cloud-account-onboarding-templates/templates/{uuid}.json    │
│                                                                       │
│  4. Quick-create URL is generated:                                   │
│     https://console.aws.amazon.com/cloudformation/home?             │
│     region=us-east-1#/stacks/quickcreate?                            │
│     stackName=OnboardingServiceRole&                                 │
│     templateURL=https://{bucket}.s3.amazonaws.com/...               │
│                                                                       │
│  5. Customer receives:                                               │
│     - CloudFormation URL (click to create stack)                     │
│     - Onboarding token                                               │
│     - External ID (for role assumption)                              │
│     - Instructions                                                   │
│                                                                       │
│  6. Customer creates stack via CloudFormation console                │
│                                                                       │
│  7. Customer verifies account with role ARN                          │
│     POST /api/v1/onboarding/aws/verify/{token}                       │
│                                                                       │
└─────────────────────────────────────────────────────────────────────┘
```

## Configuration

### Required Environment Variables

```bash
# CloudFormation template S3 bucket (must exist and be accessible)
CF_TEMPLATE_BUCKET=cloud-account-onboarding-templates

# AWS credentials (IAM role or explicit keys)
AWS_ACCOUNT_ID=123456789012
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=                    # Leave empty for IAM role
AWS_SECRET_ACCESS_KEY=                # Leave empty for IAM role
```

### S3 Bucket Setup

The S3 bucket must exist before deployment. To create it:

```bash
# Create bucket
aws s3 mb s3://cloud-account-onboarding-templates

# Enable versioning (optional but recommended)
aws s3api put-bucket-versioning \
  --bucket cloud-account-onboarding-templates \
  --versioning-configuration Status=Enabled

# Configure lifecycle rules to auto-delete old templates (optional)
aws s3api put-bucket-lifecycle-configuration \
  --bucket cloud-account-onboarding-templates \
  --lifecycle-configuration '{
    "Rules": [{
      "ID": "DeleteOldTemplates",
      "Status": "Enabled",
      "Prefix": "templates/",
      "Expiration": {"Days": 7}
    }]
  }'
```

## API Changes

### Onboarding Initiation Endpoint

**Request:**
```bash
POST /api/v1/onboarding/aws/initiate
Content-Type: application/json

{
  "account_name": "Production Account",
  "account_identifier": "prod-aws-001",
  "contact_email": "admin@company.com",
  "aws_account_number": "987654321098",
  "aws_role_name": "OnboardingServiceRole"
}
```

**Response:**
```json
{
  "status": "pending",
  "account_id": "550e8400-e29b-41d4-a716-446655440000",
  "message": "AWS account onboarding initiated",
  "cloudformation_template": "{...full JSON template...}",
  "cloudformation_url": "https://console.aws.amazon.com/cloudformation/home?region=us-east-1#/stacks/quickcreate?stackName=OnboardingServiceRole&templateURL=https%3A%2F%2Fcloud-account-onboarding-templates.s3.amazonaws.com%2Ftemplates%2Fa1b2c3d4.json",
  "instructions": "AWS Account Onboarding Instructions:\n\n1. Click the CloudFormation link provided\n...",
  "onboarding_token": "6e9a6996-6f09-4353-a1e7-2b8c4d5e6f7g",
  "external_id": "b072bdf5-cea5-4ab3-8c9d-1e2f3g4h5i6j",
  "estimated_time_minutes": 5
}
```

## CloudFormation Template

The generated template creates an IAM role with the following configuration:

```json
{
  "AWSTemplateFormatVersion": "2010-09-09",
  "Description": "IAM Role for Cloud Account Onboarding Service",
  "Resources": {
    "OnboardingRole": {
      "Type": "AWS::IAM::Role",
      "Properties": {
        "RoleName": "OnboardingServiceRole",
        "AssumeRolePolicyDocument": {
          "Version": "2012-10-17",
          "Statement": [{
            "Effect": "Allow",
            "Principal": {"AWS": "arn:aws:iam::123456789012:root"},
            "Action": "sts:AssumeRole",
            "Condition": {
              "StringEquals": {"sts:ExternalId": "external-id-value"}
            }
          }]
        },
        "ManagedPolicyArns": [
          "arn:aws:iam::aws:policy/ReadOnlyAccess"
        ]
      }
    }
  },
  "Outputs": {
    "RoleArn": {
      "Description": "ARN of the onboarding role",
      "Value": {"Fn::GetAtt": ["OnboardingRole", "Arn"]}
    }
  }
}
```

## Testing

### Unit Tests

The implementation includes comprehensive unit tests:

```bash
# Run all onboarding tests
python -m pytest tests/unit/test_onboarding_strategy.py -v

# Run specific CloudFormation test
python -m pytest tests/unit/test_onboarding_strategy.py::TestAwsOnboardingStrategy::test_generate_cloudformation_url_with_s3_upload -v
```

### Integration Test

A standalone integration test is provided:

```bash
python test_cf_url_generation.py
```

This test validates:
- CloudFormation template generation
- S3 template upload
- URL format and parameters
- Full onboarding flow

## How It Works

### 1. Template Generation (`_generate_cloudformation_template`)

The service dynamically generates a CloudFormation template with:
- Configurable role name
- External ID for secure role assumption
- Trust policy pointing to the service account
- ReadOnlyAccess policy for resource discovery

### 2. S3 Upload (`_generate_cloudformation_url`)

When generating the URL:
```python
def _generate_cloudformation_url(self, template: str) -> str:
    # Generate unique key with UUID
    template_key = f"templates/{uuid.uuid4()}.json"
    
    # Upload to S3
    self.s3_client.put_object(
        Bucket=settings.CF_TEMPLATE_BUCKET,
        Key=template_key,
        Body=template,
        ContentType="application/json"
    )
    
    # Generate S3 URL
    template_url = f"https://{settings.CF_TEMPLATE_BUCKET}.s3.amazonaws.com/{template_key}"
    
    # Build CloudFormation quick-create URL
    cf_url = (
        f"https://console.aws.amazon.com/cloudformation/home?"
        f"region={region}"
        f"#/stacks/quickcreate?"
        f"stackName=OnboardingServiceRole"
        f"&templateURL={urllib.parse.quote(template_url, safe='')}"
    )
    
    return cf_url
```

### 3. URL Encoding

AWS CloudFormation requires proper URL encoding of the `templateURL` parameter. The implementation uses `urllib.parse.quote()` to ensure special characters are properly encoded.

## Security Considerations

### Template Isolation

- Each template is stored with a unique UUID filename
- Templates can be auto-deleted via S3 lifecycle policies
- No sensitive credentials are stored in templates

### IAM Permissions

Required IAM permissions for the service account:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "s3:PutObject",
        "s3:GetObject",
        "s3:DeleteObject"
      ],
      "Resource": "arn:aws:s3:::cloud-account-onboarding-templates/*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "sts:AssumeRole",
        "sts:GetCallerIdentity"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeInstances",
        "ec2:DescribeVpcs",
        "s3:ListBuckets",
        "rds:DescribeDBInstances"
      ],
      "Resource": "*"
    }
  ]
}
```

### External ID

The generated template includes an external ID in the trust policy. This prevents confused deputy attacks by requiring:
1. Correct AWS account (service account)
2. Correct role
3. Correct external ID

## Deployment Checklist

- [ ] Create S3 bucket: `cloud-account-onboarding-templates`
- [ ] Configure bucket versioning (recommended)
- [ ] Set up lifecycle policies (optional)
- [ ] Update `.env` with `CF_TEMPLATE_BUCKET` setting
- [ ] Verify IAM permissions for service account
- [ ] Run unit tests: `pytest tests/unit/test_onboarding_strategy.py`
- [ ] Run integration test: `python test_cf_url_generation.py`
- [ ] Test onboarding flow end-to-end in development
- [ ] Deploy to staging/production

## Troubleshooting

### S3 Bucket Not Found

**Error:** `NoSuchBucket: The specified bucket does not exist`

**Solution:** Create the bucket first:
```bash
aws s3 mb s3://cloud-account-onboarding-templates
```

### Access Denied to S3

**Error:** `Access Denied` when uploading to S3

**Solution:** Verify IAM permissions:
```bash
# Check service role has s3:PutObject permission
aws iam get-role-policy --role-name <service-role> --policy-name <policy-name>
```

### CloudFormation URL Not Working

**Error:** "Invalid template URL" in CloudFormation console

**Solution:**
1. Verify S3 bucket is in same region or has cross-region access
2. Check S3 URL format: `https://{bucket}.s3.amazonaws.com/{key}`
3. Ensure URL is properly encoded (special chars → %XX)
4. Test URL in browser to confirm accessibility

### Role Assumption Fails

**Error:** `AccessDenied` when assuming role in customer account

**Solution:**
1. Verify external ID matches between template and verification request
2. Check trust policy includes service account ID
3. Ensure customer deployed CloudFormation stack successfully
4. Verify role was created with correct name

## Monitoring

Monitor the following metrics:

```python
# CloudFormation metrics
cf_urls_generated_total        # Total URLs generated
cf_template_upload_duration_ms # S3 upload latency
cf_stack_creation_duration_sec # Customer stack creation time

# Error tracking
cf_url_generation_errors       # Failed URL generation
s3_upload_errors              # S3 upload failures
role_assumption_failures      # Role assumption errors
```

## References

- [AWS CloudFormation Quick Create Link Format](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/quick-create-stacks.html)
- [AWS IAM Best Practices](https://docs.aws.amazon.com/IAM/latest/UserGuide/best-practices.html)
- [External ID for Cross-Account Access](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_condition-keys.html#condition-keys-externalid)
