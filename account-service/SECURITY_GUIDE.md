# Security Guide - Account Service and Inventory Module

## Overview

This guide covers security best practices, authentication, authorization, and threat mitigation for the Account Service and Inventory Module.

## 1. Authentication & Authorization

### 1.1 API Authentication

The Account Service uses OAuth2 with JWT tokens for API authentication.

#### Setup

```python
# In src/app/core/security.py
from fastapi.security import HTTPBearer, HTTPAuthCredentials
from jose import JWTError, jwt
from datetime import datetime, timedelta

security = HTTPBearer()

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

def create_access_token(data: dict, expires_delta: timedelta = None):
    """Create JWT access token"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(
        to_encode,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )
    return encoded_jwt

def verify_token(token: str):
    """Verify JWT token"""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(
    credentials: HTTPAuthCredentials = Depends(security)
):
    """Get current authenticated user"""
    return verify_token(credentials.credentials)
```

#### Usage in Routes

```python
from fastapi import Depends
from app.core.security import get_current_user

@router.get("/api/v1/inventory/accounts/{account_id}/resources")
async def get_resources(
    account_id: int,
    current_user: str = Depends(get_current_user)
):
    """Get resources - requires authentication"""
    # Verify user has access to this account
    user_access = await check_user_access(current_user, account_id)
    if not user_access:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return await InventoryService.get_resources(account_id)
```

### 1.2 Role-Based Access Control (RBAC)

```python
from enum import Enum
from typing import List

class Role(str, Enum):
    ADMIN = "admin"
    ACCOUNT_OWNER = "account_owner"
    VIEWER = "viewer"

def check_permission(
    required_role: Role,
    user_role: Role
) -> bool:
    """Check if user has required role"""
    role_hierarchy = {
        Role.ADMIN: [Role.ADMIN, Role.ACCOUNT_OWNER, Role.VIEWER],
        Role.ACCOUNT_OWNER: [Role.ACCOUNT_OWNER, Role.VIEWER],
        Role.VIEWER: [Role.VIEWER]
    }
    return user_role in role_hierarchy.get(required_role, [])

async def require_role(
    required_role: Role,
    current_user: str = Depends(get_current_user)
):
    """Dependency for role-based access"""
    user_role = await get_user_role(current_user)
    if not check_permission(required_role, user_role):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return current_user

# Usage
@router.delete("/api/v1/accounts/{account_id}")
async def delete_account(
    account_id: int,
    current_user: str = Depends(require_role(Role.ADMIN))
):
    """Delete account - requires admin role"""
    return await AccountService.delete(account_id)
```

## 2. Credential Management

### 2.1 Cloud Credentials Storage

Never store credentials in code or .env files for production.

#### AWS

```python
# Use IAM Roles for EC2/ECS/Lambda
import boto3
from botocore.exceptions import ClientError

def get_aws_client():
    """Get AWS client using IAM role (recommended)"""
    return boto3.client('ec2', region_name=settings.AWS_REGION)

# OR use Secrets Manager
def get_aws_credentials_from_secrets():
    """Retrieve credentials from AWS Secrets Manager"""
    client = boto3.client('secretsmanager')
    try:
        response = client.get_secret_value(
            SecretId='account-service/aws-credentials'
        )
        secret = json.loads(response['SecretString'])
        return secret['access_key_id'], secret['secret_access_key']
    except ClientError as e:
        logger.error(f"Failed to get credentials: {e}")
        raise
```

#### Azure

```python
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient

def get_azure_credentials():
    """Get Azure credentials from Key Vault"""
    credential = DefaultAzureCredential()
    
    client = SecretClient(
        vault_url=f"https://{settings.AZURE_KEY_VAULT}.vault.azure.net/",
        credential=credential
    )
    
    credentials = {
        'tenant_id': client.get_secret('azure-tenant-id').value,
        'client_id': client.get_secret('azure-client-id').value,
        'client_secret': client.get_secret('azure-client-secret').value,
    }
    return credentials
```

#### GCP

```python
from google.cloud import secretmanager

def get_gcp_credentials():
    """Get GCP credentials from Secret Manager"""
    client = secretmanager.SecretManagerServiceClient()
    
    project_id = settings.GCP_PROJECT_ID
    secret_id = "account-service-credentials"
    
    name = client.secret_version_path(
        project_id, secret_id, "latest"
    )
    response = client.access_secret_version(request={"name": name})
    
    credentials = json.loads(response.payload.data.decode('UTF-8'))
    return credentials
```

### 2.2 Credential Encryption

```python
from cryptography.fernet import Fernet
import base64
import os

class CredentialEncryption:
    """Encrypt/decrypt sensitive credentials"""
    
    def __init__(self, encryption_key: str = None):
        if not encryption_key:
            encryption_key = settings.ENCRYPTION_KEY
        self.cipher = Fernet(encryption_key.encode())
    
    def encrypt(self, data: str) -> str:
        """Encrypt credential"""
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt credential"""
        return self.cipher.decrypt(encrypted_data.encode()).decode()

# Usage
encryptor = CredentialEncryption()

# Store encrypted
encrypted_key = encryptor.encrypt("my-secret-api-key")
account.credentials_encrypted = encrypted_key

# Retrieve decrypted
decrypted_key = encryptor.decrypt(account.credentials_encrypted)
```

## 3. Data Security

### 3.1 Encryption at Rest

```sql
-- PostgreSQL with pgcrypto
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Encrypt sensitive columns
ALTER TABLE cloud_accounts ADD COLUMN credentials_encrypted bytea;

-- Insert encrypted data
INSERT INTO cloud_accounts (id, credentials_encrypted)
VALUES (1, pgp_sym_encrypt('my-secret', 'encryption-key'));

-- Retrieve and decrypt
SELECT pgp_sym_decrypt(credentials_encrypted, 'encryption-key')
FROM cloud_accounts WHERE id = 1;
```

### 3.2 Encryption in Transit

```python
# Enforce HTTPS
app.add_middleware(
    HTTPSRedirectMiddleware  # Redirect HTTP to HTTPS
)

# HSTS Header
app.add_middleware(
    HSTSMiddleware,
    max_age=31536000  # 1 year
)

# Secure cookies
session_middleware = SessionMiddleware(
    app,
    secret_key=settings.SECRET_KEY,
    https_only=True,
    same_site="Strict"
)
```

### 3.3 Data Masking

```python
from functools import wraps

def mask_sensitive_data(data: dict) -> dict:
    """Mask PII and credentials in logs/responses"""
    sensitive_fields = [
        'password', 'api_key', 'secret', 'token',
        'access_key', 'private_key', 'credentials'
    ]
    
    masked = data.copy()
    for field in sensitive_fields:
        if field in masked:
            value = str(masked[field])
            if len(value) > 4:
                masked[field] = value[:2] + '*' * (len(value) - 4) + value[-2:]
            else:
                masked[field] = '***'
    
    return masked

# Usage in logging
logger.info(f"Account created: {mask_sensitive_data(account_data)}")
```

## 4. Input Validation & Sanitization

### 4.1 Request Validation

```python
from pydantic import BaseModel, Field, validator, constr
from typing import Optional

class CreateAccountRequest(BaseModel):
    """Validated account creation request"""
    
    account_name: constr(
        min_length=1,
        max_length=255,
        regex=r'^[a-zA-Z0-9\-_. ]+$'  # Only alphanumeric, dash, underscore, dot, space
    )
    provider: str = Field(..., regex=r'^(aws|azure|gcp)$')
    external_account_id: constr(min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    
    @validator('account_name')
    def validate_name(cls, v):
        """Additional validation for account name"""
        if any(char in v for char in ['<', '>', '&', '"', "'"]):
            raise ValueError('Invalid characters in account name')
        return v.strip()
    
    class Config:
        max_anystr_length = 255  # Prevent extremely long strings
```

### 4.2 SQL Injection Prevention

The system uses SQLAlchemy ORM which prevents SQL injection:

```python
# ✅ Safe - uses parameterized queries
resources = await session.execute(
    select(DiscoveredResource).where(
        DiscoveredResource.cloud_account_id == account_id
    )
)

# ❌ Never do this - vulnerable to injection
resources = await session.execute(
    f"SELECT * FROM discovered_resources WHERE account_id = {account_id}"
)
```

### 4.3 XSS Prevention

```python
from html import escape

def sanitize_html(content: str) -> str:
    """Escape HTML to prevent XSS"""
    return escape(content)

# In routes
@router.post("/api/v1/accounts/{account_id}/notes")
async def add_note(account_id: int, content: str):
    # Sanitize user input
    safe_content = sanitize_html(content)
    return await AccountService.add_note(account_id, safe_content)
```

## 5. Audit & Logging

### 5.1 Comprehensive Audit Logging

```python
from app.models import AuditLog
from datetime import datetime

async def log_action(
    session: AsyncSession,
    action: str,
    resource_type: str,
    resource_id: int,
    performed_by: str,
    changes: dict,
    ip_address: str
):
    """Log all actions for audit trail"""
    audit = AuditLog(
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        performed_by=performed_by,
        changes=changes,
        ip_address=ip_address,
        created_at=datetime.utcnow()
    )
    session.add(audit)
    await session.commit()
    return audit

# Usage
await log_action(
    session,
    action="update",
    resource_type="cloud_account",
    resource_id=account_id,
    performed_by=current_user,
    changes={"status": "active"},
    ip_address=request.client.host
)
```

### 5.2 Secure Logging

```python
import logging
import json
from app.core.logging import get_logger

logger = get_logger(__name__)

# Log sensitive operations
class AuditLogger:
    @staticmethod
    def log_sensitive_operation(
        action: str,
        resource: str,
        user: str,
        status: str,
        details: dict = None
    ):
        """Log sensitive operations with masking"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "resource": resource,
            "user": user,  # Never log full user credentials
            "status": status,
            "details": mask_sensitive_data(details or {})
        }
        
        # Only log to secure endpoint
        logger.warning(json.dumps(log_entry))

# Usage
AuditLogger.log_sensitive_operation(
    action="account_verification",
    resource="cloud_account:123",
    user="admin@company.com",
    status="success"
)
```

## 6. Rate Limiting & DDoS Protection

### 6.1 Rate Limiting

```python
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request, exc):
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded"}
    )

# Apply to routes
@router.post("/api/v1/accounts")
@limiter.limit("10/minute")
async def create_account(request: Request, account: CreateAccountRequest):
    return await AccountService.create(account)

# Per-user rate limiting
@router.get("/api/v1/inventory/accounts/{account_id}/resources")
@limiter.limit("100/minute")
async def get_resources(
    request: Request,
    account_id: int,
    current_user: str = Depends(get_current_user)
):
    return await InventoryService.get_resources(account_id)
```

### 6.2 Timeout Protection

```python
from fastapi import BackgroundTasks
from asyncio import wait_for, TimeoutError as AsyncTimeoutError

@router.post("/api/v1/inventory/accounts/{account_id}/sync")
async def sync_inventory(account_id: int):
    """Trigger inventory sync with timeout"""
    try:
        result = await wait_for(
            InventoryService.discover_all_resources(account_id),
            timeout=300  # 5 minute timeout
        )
        return result
    except AsyncTimeoutError:
        logger.error(f"Inventory sync timeout for account {account_id}")
        raise HTTPException(
            status_code=504,
            detail="Inventory sync timed out"
        )
```

## 7. Vulnerability Management

### 7.1 Dependency Security

```bash
# Check for vulnerable dependencies
pip install safety
safety check

# Or use pip-audit
pip install pip-audit
pip-audit
```

### 7.2 OWASP Top 10

**A1: Broken Access Control**
- ✅ Implement RBAC
- ✅ Verify user has access to resources
- ✅ Audit all access attempts

**A2: Cryptographic Failures**
- ✅ Use HTTPS everywhere
- ✅ Encrypt credentials at rest
- ✅ Rotate encryption keys regularly

**A3: Injection**
- ✅ Use parameterized queries (SQLAlchemy ORM)
- ✅ Validate and sanitize inputs
- ✅ Escape HTML output

**A4: Insecure Design**
- ✅ Threat modeling during design
- ✅ Security reviews in code
- ✅ Principle of least privilege

**A5: Security Misconfiguration**
- ✅ Use secure defaults
- ✅ Disable unnecessary features
- ✅ Security headers (HSTS, CSP, etc.)

**A6: Vulnerable Components**
- ✅ Keep dependencies updated
- ✅ Monitor for CVEs
- ✅ Remove unused dependencies

**A7: Authentication Failures**
- ✅ Use strong passwords/tokens
- ✅ MFA where possible
- ✅ Secure session management

**A8: Software/Data Integrity**
- ✅ Sign and verify code updates
- ✅ Use trusted package repositories
- ✅ Secure build pipeline

**A9: Logging & Monitoring**
- ✅ Log all security events
- ✅ Monitor for suspicious activity
- ✅ Alert on anomalies

**A10: SSRF**
- ✅ Validate URLs before requests
- ✅ Whitelist allowed destinations
- ✅ Disable unnecessary cloud metadata endpoints

## 8. Incident Response

### 8.1 Security Incident Procedure

1. **Detect** - Monitor logs and metrics for anomalies
2. **Assess** - Determine severity and scope
3. **Contain** - Limit impact (disable account, revoke tokens, etc.)
4. **Eradicate** - Remove the threat
5. **Recover** - Restore systems to normal state
6. **Document** - Record incident details
7. **Review** - Implement preventive measures

### 8.2 Emergency Actions

```python
async def emergency_disable_account(account_id: int, reason: str):
    """Immediately disable a compromised account"""
    account = await AccountService.get_by_id(account_id)
    account.is_active = False
    account.status = "disabled"
    
    # Log incident
    await log_action(
        session,
        action="emergency_disable",
        resource_type="cloud_account",
        resource_id=account_id,
        performed_by="system",
        changes={"status": "disabled", "reason": reason},
        ip_address="system"
    )
    
    # Revoke all tokens
    await TokenService.revoke_all_for_account(account_id)
    
    # Alert security team
    await send_security_alert(f"Account {account_id} disabled: {reason}")

async def revoke_all_credentials(account_id: int):
    """Revoke all cloud credentials for an account"""
    await AwsService.revoke_access_keys(account_id)
    await AzureService.revoke_app_credentials(account_id)
    await GcpService.revoke_service_accounts(account_id)
```

## 9. Security Testing

### 9.1 Security Tests

```python
# tests/test_security.py
import pytest
from fastapi.testclient import TestClient

@pytest.mark.asyncio
async def test_unauthorized_access_blocked():
    """Verify unauthenticated users cannot access protected endpoints"""
    response = client.get("/api/v1/accounts/1/details")
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_sql_injection_prevented():
    """Verify SQL injection attempts are prevented"""
    malicious_input = "1; DROP TABLE cloud_accounts; --"
    response = client.get(f"/api/v1/accounts/{malicious_input}")
    assert response.status_code == 422  # Validation error
    assert "cloud_accounts" not in str(response.content)

@pytest.mark.asyncio
async def test_xss_prevented():
    """Verify XSS attacks are sanitized"""
    xss_payload = "<script>alert('xss')</script>"
    response = client.post(
        "/api/v1/accounts",
        json={"account_name": xss_payload}
    )
    # Should either reject or sanitize
    assert "<script>" not in str(response.json())

@pytest.mark.asyncio
async def test_csrf_protection():
    """Verify CSRF tokens are required"""
    response = client.post(
        "/api/v1/accounts",
        json={"account_name": "test"}
    )
    assert response.status_code == 403
```

## 10. Compliance

### 10.1 Data Protection

- **GDPR**: Right to access, delete, portability
- **HIPAA**: PHI encryption and access controls
- **PCI DSS**: Credit card data handling
- **SOC 2**: Security controls and monitoring

### 10.2 Compliance Checks

```python
async def ensure_gdpr_compliance():
    """Ensure GDPR compliance"""
    # Right to access - audit logs
    # Right to delete - data deletion with verification
    # Data portability - export in standard format
    # Privacy by design - encrypt PII
    pass

async def ensure_hipaa_compliance():
    """Ensure HIPAA compliance"""
    # Encryption at rest and in transit
    # Access controls and audit trails
    # Integrity controls
    # Authentication and authorization
    pass
```

## Security Checklist

- [ ] All endpoints require authentication
- [ ] Role-based access control implemented
- [ ] Credentials stored in secrets manager
- [ ] Data encrypted at rest and in transit
- [ ] Input validation and sanitization
- [ ] SQL injection prevention (ORM)
- [ ] XSS prevention
- [ ] CSRF protection
- [ ] Rate limiting enabled
- [ ] Audit logging configured
- [ ] Security headers set
- [ ] Dependencies updated and scanned
- [ ] HTTPS enforced
- [ ] Database backups encrypted
- [ ] Incident response plan documented
- [ ] Security testing in CI/CD
- [ ] Staff training completed
- [ ] Third-party security audit done
