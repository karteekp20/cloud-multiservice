# Deployment Verification Checklist

## Code Quality

### Unit Tests
```bash
python -m pytest tests/unit/test_onboarding_strategy.py -v
# Expected: 17 passed
```

### Integration Test
```bash
python test_cf_url_generation.py
# Expected: ALL TESTS PASSED ✓
```

### Code Style
```bash
python -m pylint src/app/services/aws_onboarding_strategy.py
python -m flake8 src/app/services/aws_onboarding_strategy.py
```

## Configuration Verification

### Settings Check
- [ ] `CF_TEMPLATE_BUCKET` configured in `.env`
- [ ] `AWS_ACCOUNT_ID` set correctly
- [ ] `AWS_REGION` set to primary region
- [ ] AWS credentials properly configured

### S3 Bucket Verification
```bash
# Verify bucket exists
aws s3 ls s3://cloud-account-onboarding-templates/

# Test write permission
aws s3 cp test_file.txt s3://cloud-account-onboarding-templates/
aws s3 rm s3://cloud-account-onboarding-templates/test_file.txt

# Check bucket policies
aws s3api get-bucket-policy --bucket cloud-account-onboarding-templates
```

## API Testing

### Endpoint Test
```bash
# Test onboarding initiation
curl -X POST http://localhost:8001/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Test Account",
    "account_identifier": "test-001",
    "contact_email": "test@example.com",
    "aws_account_number": "987654321098",
    "aws_role_name": "OnboardingServiceRole"
  }'

# Expected Response: Should include cloudformation_url with S3 template
```

### URL Validation
- [ ] CloudFormation URL format is correct
- [ ] S3 bucket name is in URL
- [ ] Template UUID in URL is unique
- [ ] URL is properly encoded
- [ ] stackName parameter is present
- [ ] templateURL parameter is present

## Security Verification

### External ID Check
```bash
# Verify external ID is generated and unique
# Check CloudFormation template includes it in trust policy
```

### IAM Permissions Check
```bash
# Verify service role has required permissions
aws iam get-user-policy --user-name <service-user> --policy-name <policy>

# Should include:
# - s3:PutObject
# - s3:GetObject (optional)
# - sts:AssumeRole
# - sts:GetCallerIdentity
```

### S3 Access Control
- [ ] Bucket access logging enabled
- [ ] Object public access blocked
- [ ] Lifecycle policies configured (templates auto-deleted after 7 days)
- [ ] Versioning enabled (recommended)

## Performance Baseline

### Metrics to Monitor
```
- Template generation time: < 100ms
- S3 upload time: < 500ms
- URL generation time: < 50ms
- Total onboarding initiation: < 1s
```

### Load Test
```bash
# Simulate multiple concurrent onboarding requests
ab -n 100 -c 10 http://localhost:8001/api/v1/onboarding/aws/initiate
```

## Documentation Verification

- [ ] CLOUDFORMATION_SETUP.md is complete
- [ ] CLOUDFORMATION_IMPROVEMENTS.md is accurate
- [ ] API documentation includes new URL format
- [ ] Installation guide updated with S3 setup
- [ ] Troubleshooting guide covers common issues

## Staging Deployment

### Pre-deployment
- [ ] All tests passing
- [ ] Code review completed
- [ ] S3 bucket created in staging
- [ ] Environment variables configured
- [ ] Database migrations applied

### Post-deployment
- [ ] Service starts without errors
- [ ] Health check endpoint responds
- [ ] Logs show no errors
- [ ] CloudFormation URLs are generated correctly
- [ ] S3 uploads are successful

### Smoke Tests
```bash
# 1. Test onboarding initiation
# 2. Verify response includes URL
# 3. Copy URL to browser
# 4. Verify CloudFormation console opens
# 5. Confirm template loads in console
# 6. Verify stack name is pre-filled
```

## Production Deployment

### Pre-deployment Checklist
- [ ] Staging deployment verified successful
- [ ] Performance tests passed
- [ ] Security audit completed
- [ ] Backup of current code taken
- [ ] Rollback plan documented

### Post-deployment Monitoring
- [ ] Monitor error rates for 1 hour
- [ ] Check S3 upload metrics
- [ ] Monitor CloudFormation stack creation success rates
- [ ] Review customer feedback
- [ ] Check database for verification completion rates

### Rollback Plan
If issues occur:
1. Revert `aws_onboarding_strategy.py` to previous version
2. Revert config changes
3. Restart service
4. Monitor for 30 minutes
5. Post-incident review

## Sign-off

### Development Team
- [ ] Code review approved
- [ ] Tests reviewed and passing
- [ ] Documentation reviewed

### QA Team
- [ ] Staging tests passed
- [ ] Integration tests passed
- [ ] Security scan passed

### DevOps Team
- [ ] S3 bucket configured
- [ ] IAM permissions verified
- [ ] Monitoring configured
- [ ] Alerts configured

### Product Team
- [ ] Feature functionality verified
- [ ] Customer requirements met
- [ ] Documentation adequate

## Go/No-Go Decision

- [ ] **GO** - All checks passed, ready to deploy
- [ ] **NO-GO** - Blocking issues found, see details above

**Approval Date:** ___________
**Approved By:** ___________
**Deployment Date:** ___________

---

## Post-Deployment Metrics (First Week)

| Metric | Target | Actual |
|--------|--------|--------|
| Onboarding success rate | > 95% | ___ |
| Avg initiation time | < 1s | ___ |
| S3 upload success rate | > 99% | ___ |
| CloudFormation URL validity | 100% | ___ |
| Customer satisfaction | > 4.5/5 | ___ |

