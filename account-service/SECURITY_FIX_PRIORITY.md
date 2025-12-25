# Security Fix Priority & Action Plan

## Quick Summary

| Category | Current | Status | Action |
|----------|---------|--------|--------|
| **Authentication** | ❌ Not implemented | 🔴 CRITICAL | Implement immediately |
| **Authorization** | ❌ Not implemented | 🔴 CRITICAL | Implement immediately |
| **Audit Logging** | ❌ Not implemented | 🟠 HIGH | Add before production |
| **Rate Limiting** | ❌ Not implemented | 🟠 HIGH | Add before production |
| **Caching** | ✅ Partially done | 🟡 MEDIUM | Optimize |
| **Encryption** | ❌ Not done | 🟡 MEDIUM | Add for sensitive data |

---

## 🔴 CRITICAL (Do First)

### 1. Implement Authentication (JWT/OAuth2)

**Current Risk**: Anyone can access any account_id

**Fix**:
```python
# src/app/core/security.py
from fastapi.security import HTTPBearer
from jose import jwt

security = HTTPBearer()

async def get_current_user(
    credentials: HTTPAuthCredentials = Depends(security)
) -> str:
    """Get authenticated user from JWT token"""
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=["HS256"]
        )
        user_id = payload.get("sub")
        if not user_id:
            raise HTTPException(status_code=401)
        return user_id
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

**Apply to all endpoints**:
```python
@router.get("/accounts/{account_id}/resources")
async def list_resources(
    account_id: int,
    current_user: str = Depends(get_current_user),  # ← Add this
    db: AsyncSession = Depends(get_db)
):
    ...
```

**Effort**: 2-3 hours
**Impact**: CRITICAL - Blocks data leakage

---

### 2. Implement Authorization (Ownership Verification)

**Current Risk**: User can access accounts they don't own

**Fix**:
```python
# src/app/repositories/cloud_account_repository.py
async def verify_user_access(
    self,
    user_id: str,
    account_id: int
) -> bool:
    """Verify user has access to this account"""
    query = select(CloudAccount).where(
        and_(
            CloudAccount.id == account_id,
            CloudAccount.owner_id == user_id  # ← Need to add owner_id field
        )
    )
    result = await self.db.execute(query)
    return result.scalars().first() is not None
```

**Or use organization check**:
```python
async def verify_org_access(
    self,
    user_id: str,
    account_id: int
) -> bool:
    """Verify user's org matches account's org"""
    user_org = await get_user_organization(user_id)
    account = await self.get_by_id(account_id)
    
    if not account:
        return False
    
    return account.organization_id == user_org
```

**Apply to all account endpoints**:
```python
@router.get("/accounts/{account_id}/resources")
async def list_resources(
    account_id: int,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # NEW: Verify authorization
    has_access = await verify_user_access(current_user, account_id, db)
    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")
    
    # Safe to proceed
    resources = await repo.list_by_account(account_id)
    return resources
```

**Effort**: 3-4 hours
**Impact**: CRITICAL - Prevents unauthorized access

---

### 3. Add Organization-Level Filtering

**Current Risk**: Cross-organization data leakage

**Fix - Model Change**:
```python
# src/app/models.py
class CloudAccount(SQLModel, table=True):
    ...
    organization_id: str = Field(index=True)  # Make required, not optional
    owner_id: str = Field(index=True)  # Add owner field
```

**Fix - Query Change**:
```python
# All queries must include organization filter
async def list_by_account(
    self,
    cloud_account_id: int,
    organization_id: str,  # Add parameter
    skip: int = 0,
    limit: int = 100
):
    query = select(DiscoveredResource).join(CloudAccount).where(
        and_(
            DiscoveredResource.cloud_account_id == cloud_account_id,
            CloudAccount.organization_id == organization_id  # ← Add filter
        )
    ).offset(skip).limit(limit)
    
    result = await self.db.execute(query)
    return result.scalars().all()
```

**Effort**: 4-5 hours (requires DB migration)
**Impact**: CRITICAL - Prevents org crossover

---

## 🟠 HIGH (Do Next)

### 4. Implement Rate Limiting

**Current Risk**: DoS attacks

**Fix**:
```python
# Install: pip install slowapi

from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request, exc):
    return JSONResponse(
        status_code=429,
        content={"detail": "Rate limit exceeded"}
    )

# Apply to endpoints
@router.get("/accounts/{account_id}/resources")
@limiter.limit("100/minute")  # 100 requests per minute
async def list_resources(
    request: Request,
    account_id: int,
    ...
):
    ...
```

**Recommended Limits**:
```python
# By endpoint type
@limiter.limit("100/minute")      # List operations
async def list_resources(...): ...

@limiter.limit("10/minute")       # Write operations
async def create_account(...): ...

@limiter.limit("1000/minute")     # Bulk imports
async def import_resources(...): ...
```

**Effort**: 1-2 hours
**Impact**: HIGH - Prevents DoS

---

### 5. Implement Audit Logging

**Current Risk**: Can't detect unauthorized access

**Fix - Add AuditLog model**:
```python
# src/app/models.py
class AuditLog(SQLModel, table=True):
    """Track all data access and modifications"""
    __tablename__ = "audit_logs"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    account_id: int = Field(index=True)
    organization_id: str = Field(index=True)
    action: str  # "list_resources", "create_account", etc.
    resource_type: str  # "resource", "account", etc.
    resource_id: Optional[int] = None
    ip_address: str
    status: str  # "success", "forbidden", "not_found"
    details: Optional[Dict[str, Any]] = Field(sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
```

**Fix - Log access**:
```python
# src/app/services/audit_service.py
async def log_access(
    user_id: str,
    account_id: int,
    organization_id: str,
    action: str,
    ip_address: str,
    status: str,
    db: AsyncSession
):
    """Log data access for security auditing"""
    log = AuditLog(
        user_id=user_id,
        account_id=account_id,
        organization_id=organization_id,
        action=action,
        ip_address=ip_address,
        status=status
    )
    db.add(log)
    await db.commit()
```

**Apply to routes**:
```python
@router.get("/accounts/{account_id}/resources")
async def list_resources(
    request: Request,
    account_id: int,
    current_user: str = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    try:
        # Log the access attempt
        await log_access(
            user_id=current_user,
            account_id=account_id,
            organization_id=user_org,
            action="list_resources",
            ip_address=request.client.host,
            status="success",
            db=db
        )
        
        resources = await repo.list_by_account(account_id)
        return resources
    except Exception as e:
        # Log failures too
        await log_access(
            user_id=current_user,
            account_id=account_id,
            action="list_resources",
            status="error",
            details={"error": str(e)}
        )
        raise
```

**Effort**: 2-3 hours
**Impact**: HIGH - Detects breaches

---

## 🟡 MEDIUM (Do Later)

### 6. Add Result Caching

**Current**: Already partially implemented
**Improvement**: Expand to more endpoints

```python
from app.inventory.cache import inventory_cache

@router.get("/accounts/{account_id}/summary")
async def get_summary(account_id: int):
    # Check cache
    cache_key = f"summary:{account_id}"
    cached = inventory_cache.get(cache_key)
    if cached:
        return cached
    
    # Calculate if not cached
    total = await count_resources(account_id)
    by_type = await count_by_type(account_id)
    by_state = await count_by_state(account_id)
    
    summary = {
        "total": total,
        "by_type": by_type,
        "by_state": by_state
    }
    
    # Cache for 5 minutes
    inventory_cache.set(cache_key, summary, ttl=300)
    
    return summary
```

**Effort**: 1 hour per endpoint
**Impact**: MEDIUM - Reduces DB load by 90%

---

### 7. Implement Field Encryption

**Current**: Fields stored plaintext
**Risk**: Database compromise exposes data

**Fix for sensitive fields**:
```python
from cryptography.fernet import Fernet

class EncryptionService:
    def __init__(self, key: str):
        self.cipher = Fernet(key.encode())
    
    def encrypt(self, data: str) -> str:
        return self.cipher.encrypt(data.encode()).decode()
    
    def decrypt(self, encrypted: str) -> str:
        return self.cipher.decrypt(encrypted.encode()).decode()

# Apply to sensitive fields
encryptor = EncryptionService(settings.ENCRYPTION_KEY)

# Before saving
resource.tags = encryptor.encrypt(json.dumps(resource.tags))
resource.metadata = encryptor.encrypt(json.dumps(resource.metadata))

# When retrieving
tags = json.loads(encryptor.decrypt(resource.tags))
```

**Effort**: 2-3 hours
**Impact**: MEDIUM - Protects against DB breach

---

## Implementation Order

### Week 1: CRITICAL Fixes
```
Day 1-2: Authentication (JWT)
Day 3-4: Authorization (Ownership check)
Day 5: Organization filtering
```

### Week 2: HIGH Priority
```
Day 1-2: Rate limiting
Day 3-5: Audit logging
```

### Week 3: MEDIUM Improvements
```
Day 1-3: Caching optimization
Day 4-5: Field encryption
```

---

## Validation Checklist

After each fix, validate:

```bash
# 1. Unit tests pass
pytest tests/ -v

# 2. Security test passes
pytest tests/test_security.py -v

# 3. Load test shows improvement
# 4. No data leakage
# 5. Logs show access attempts
```

---

## Cost/Benefit

| Fix | Time | Impact | Priority |
|-----|------|--------|----------|
| Auth | 2-3h | CRITICAL | 1st |
| Authz | 3-4h | CRITICAL | 2nd |
| Org Filter | 4-5h | CRITICAL | 3rd |
| Rate Limit | 1-2h | HIGH | 4th |
| Audit Log | 2-3h | HIGH | 5th |
| Caching | 1h/endpoint | MEDIUM | 6th |
| Encryption | 2-3h | MEDIUM | 7th |

**Total Time**: ~20-25 hours = 2.5-3 days of development

**Impact**: Transforms from "Not Production Ready" to "Enterprise Ready"

---

## Go/No-Go Decision

**Before deploying to production, you MUST complete**:
- [ ] Authentication (JWT/OAuth2)
- [ ] Authorization (Ownership verification)
- [ ] Organization isolation
- [ ] Rate limiting
- [ ] Audit logging

**Nice to have before production**:
- [ ] Caching optimization
- [ ] Field encryption
- [ ] Security audit

**Current recommendation**: **DO NOT DEPLOY without critical fixes**

Status: 🔴 **NOT PRODUCTION READY** (until critical fixes done)

After critical fixes: 🟢 **PRODUCTION READY**
