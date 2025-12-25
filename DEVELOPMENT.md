# Development Guide

## Local Development Workflow

### Option 1: Develop All Services with Docker

**Best for:** Testing full system integration

```bash
cd /path/to/cloud-multiservice
./scripts/start.sh          # Starts all services + databases
docker-compose logs -f      # Monitor all services
./scripts/stop.sh           # Stop when done
```

### Option 2: Develop Single Service Locally

**Best for:** Focused development on one service

```bash
# Start infrastructure only (no API services)
cd /path/to/cloud-multiservice
docker-compose up postgres redis -d

# In another terminal, develop your service
cd account-service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with correct database URLs

# Run the service
uvicorn src.main:app --port 8001 --reload
```

Update `.env` for local development:
```
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/cloud_db
REDIS_URL=redis://localhost:6379/0
```

### Option 3: Mixed Mode (Service + Docker)

**Best for:** Testing service with other running services

```bash
# Start all services except the one you're developing
docker-compose up --scale api-gateway=0 account-service=0

# In another terminal, develop api-service
cd api-service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn src.main:app --port 8000 --reload
```

## Code Structure

### Adding a New Endpoint

**File:** `account-service/src/app/routes/accounts.py` (create this)

```python
from fastapi import APIRouter, HTTPException
from app.core.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("/")
async def list_accounts():
    """List all cloud accounts"""
    logger.info("Listing accounts")
    return {"accounts": []}


@router.get("/{account_id}")
async def get_account(account_id: str):
    """Get specific account"""
    logger.info(f"Getting account {account_id}")
    return {"id": account_id, "name": "Example Account"}


@router.post("/")
async def create_account(name: str, provider: str):
    """Create new account"""
    logger.info(f"Creating account {name}")
    return {"id": "123", "name": name, "provider": provider}
```

**Then in `src/main.py`, add to app:**

```python
from app.routes import accounts

app.include_router(
    accounts.router,
    prefix="/api/v1",
)
```

### Adding Models

**File:** `account-service/src/app/models.py`

```python
from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class CloudAccount(SQLModel, table=True):
    """Cloud account database model"""
    __tablename__ = "accounts"
    
    id: Optional[str] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    provider: str
    account_number: str
    status: str = "active"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
```

### Adding Services/Business Logic

**File:** `account-service/src/app/services/account_service.py`

```python
from app.core.logging import get_logger
from app.repositories.account_repository import AccountRepository

logger = get_logger(__name__)


class AccountService:
    """Business logic for accounts"""
    
    def __init__(self, repository: AccountRepository):
        self.repository = repository
    
    async def create_account(self, name: str, provider: str):
        logger.info(f"Creating account {name}")
        # Add business logic here
        return {"id": "123", "name": name}
    
    async def get_account(self, account_id: str):
        logger.info(f"Getting account {account_id}")
        return self.repository.get(account_id)
```

### Adding Repositories (Data Access)

**File:** `account-service/src/app/repositories/account_repository.py`

```python
from sqlmodel import Session, select
from app.models import CloudAccount
from app.core.logging import get_logger

logger = get_logger(__name__)


class AccountRepository:
    """Data access for accounts"""
    
    def __init__(self, session: Session):
        self.session = session
    
    async def get(self, account_id: str) -> CloudAccount:
        statement = select(CloudAccount).where(CloudAccount.id == account_id)
        return await self.session.exec(statement)
    
    async def create(self, account: CloudAccount) -> CloudAccount:
        self.session.add(account)
        await self.session.commit()
        await self.session.refresh(account)
        return account
```

## Testing

### Unit Tests

**File:** `account-service/tests/unit/test_account_service.py`

```python
import pytest
from unittest.mock import Mock
from app.services.account_service import AccountService


@pytest.mark.asyncio
async def test_create_account():
    # Mock repository
    mock_repo = Mock()
    service = AccountService(mock_repo)
    
    # Test
    result = await service.create_account("My Account", "aws")
    
    # Assert
    assert result["name"] == "My Account"
```

Run tests:
```bash
cd account-service
pytest tests/ -v
```

### Integration Tests

**File:** `account-service/tests/integration/test_api.py`

```python
import pytest
from httpx import AsyncClient
from main import app


@pytest.mark.asyncio
async def test_health_endpoint():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
```

Run with Docker:
```bash
docker-compose exec account-service pytest tests/ -v
```

## Debugging

### View Service Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f account-service

# Last 100 lines
docker-compose logs --tail=100 account-service

# Specific time range
docker-compose logs --since 10m account-service
```

### Interactive Shell

```bash
# Connect to running container
docker-compose exec account-service bash

# Then inside container
python -c "print('test')"
ls -la /app
env | grep DATABASE
```

### Port Conflicts

```bash
# Find what's using a port
lsof -i :8001

# Kill process
kill -9 <PID>

# Or use different port
uvicorn src.main:app --port 8011 --reload
```

## Common Tasks

### Update Dependencies

```bash
cd account-service
pip install -r requirements.txt --upgrade
pip freeze > requirements.txt  # Update file
```

### Database Migrations (Future)

```bash
cd account-service

# Create migration
alembic revision --autogenerate -m "Add account table"

# Run migration
alembic upgrade head

# Downgrade
alembic downgrade -1
```

### Add New Service

1. Create directory:
```bash
mkdir new-service/src
```

2. Copy template from existing service

3. Update port and name in docker-compose.yml

4. Add to docker-compose services section

### Environment Variables

Each service has `.env.example`. When deploying:

1. Copy `.env.example` to `.env`
2. Update values for environment
3. **Never commit `.env` file**
4. Add to `.gitignore`

Example `.env`:
```
ENVIRONMENT=production
DEBUG=false
SECRET_KEY=<strong-random-key>
DATABASE_URL=postgresql+asyncpg://produser:strongpass@prod-db.aws.rds.amazonaws.com:5432/cloud_db
REDIS_URL=redis://prod-redis.aws.elasticache.amazonaws.com:6379/0
```

## Performance Tips

### Async Best Practices

✓ Use `async def` for all endpoints
✓ Use `await` for I/O operations
✓ Use connection pools (configured)
✓ Avoid blocking operations in async code

### Caching

```python
from aioredis import Redis

async def get_account(account_id: str, redis: Redis):
    # Try cache first
    cached = await redis.get(f"account:{account_id}")
    if cached:
        return json.loads(cached)
    
    # Get from DB
    account = await db.get_account(account_id)
    
    # Store in cache
    await redis.setex(f"account:{account_id}", 3600, json.dumps(account))
    
    return account
```

### Connection Pooling

Already configured in `requirements.txt`:
- `asyncpg` - async PostgreSQL
- `aioredis` - async Redis
- Pool sizes set in config

### Logging Performance

JSON logging is fast. Use structured fields:

```python
logger.info(
    "Account created",
    extra={
        "account_id": "123",
        "provider": "aws",
        "duration_ms": 145
    }
)
```

## Troubleshooting

### Service won't start

```bash
# Check logs
docker-compose logs account-service

# Common issues:
# - Port already in use
# - Missing environment variables
# - Database not ready
# - Invalid configuration
```

### Database errors

```bash
# Check if PostgreSQL is running
docker-compose logs postgres

# Connect to database
psql -h localhost -U user -d cloud_db

# Check tables
\dt

# Check database is accessible
pg_isready -h localhost -p 5432
```

### Redis connection errors

```bash
# Test Redis
redis-cli ping

# Check if running
docker-compose logs redis

# Restart
docker-compose restart redis
```

## Code Standards

### Style

- Use Black for formatting
- Use isort for imports
- Use mypy for type checking

```bash
cd account-service
black src/
isort src/
mypy src/
```

### Imports

```python
# Order:
# 1. Standard library
import json
from typing import Optional

# 2. Third party
from fastapi import APIRouter
from sqlmodel import Session

# 3. Local
from app.core.logging import get_logger
from app.repositories import account_repository
```

### Naming

- Modules: `snake_case`
- Classes: `PascalCase`
- Functions/variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE`

### Documentation

```python
async def create_account(name: str, provider: str) -> dict:
    """
    Create a new cloud account.
    
    Args:
        name: Account name
        provider: Cloud provider (aws, azure, gcp)
    
    Returns:
        Created account data
    
    Raises:
        ValidationError: If input invalid
    """
    pass
```

## Next Steps

1. Implement database models in account-service
2. Add repository pattern for data access
3. Create service layer with business logic
4. Add REST endpoints
5. Write unit and integration tests
6. Add inter-service communication
7. Implement authentication
8. Add notification events
