# Running the Account Service Locally

Quick start guide for development and testing.

## Prerequisites

- Python 3.10+
- PostgreSQL (optional, uses SQLite by default)
- Redis (optional for caching)
- Git

## Quick Start

### 1. Clone and Setup

```bash
# Clone repository
git clone <repo-url>
cd account-service

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Or use Poetry
poetry install
```

### 2. Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit .env for local development (defaults to SQLite)
ENVIRONMENT=development
DATABASE_URL=sqlite+aiosqlite:///./account_service.db
DEBUG=true
```

### 3. Run the Application

```bash
# Activate virtual environment
source venv/bin/activate

# Run the server
python -m uvicorn src.main:app --reload --host 0.0.0.0 --port 8001

# Or use the Makefile
make run
```

Server will be available at `http://localhost:8001`

### 4. Access Documentation

- **OpenAPI (Swagger)**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc
- **Health Check**: http://localhost:8001/health

## Common Commands

### Run Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_inventory_cache.py -v

# Run specific test class
pytest tests/test_inventory_cache.py::TestCacheEntry -v

# Run with coverage
pytest tests/ --cov=src/app --cov-report=html
```

### Database

```bash
# Create database tables
python -c "import asyncio; from app.core.database import init_db; asyncio.run(init_db())"

# Connect to SQLite database
sqlite3 account_service.db

# Reset database (development only)
rm account_service.db
python -c "import asyncio; from app.core.database import init_db; asyncio.run(init_db())"
```

### Code Quality

```bash
# Format code
black src/ tests/

# Check code style
flake8 src/ tests/

# Type checking
mypy src/

# Security checks
bandit -r src/

# All checks
make lint
```

## API Examples

### 1. Health Check

```bash
curl http://localhost:8001/health
```

### 2. Create Account (Onboarding)

```bash
curl -X POST http://localhost:8001/api/v1/onboarding/accounts \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My AWS Account",
    "provider": "aws",
    "external_account_id": "123456789012"
  }'
```

### 3. List Inventory Resources

```bash
curl http://localhost:8001/api/v1/inventory/accounts/1/resources
```

### 4. Get Resource Summary

```bash
curl http://localhost:8001/api/v1/inventory/accounts/1/summary
```

### 5. Trigger Inventory Sync

```bash
curl -X POST http://localhost:8001/api/v1/inventory/accounts/1/sync
```

## Project Structure

```
account-service/
├── src/
│   ├── main.py                    # FastAPI app entry point
│   ├── app/
│   │   ├── core/
│   │   │   ├── config.py          # Settings configuration
│   │   │   ├── database.py        # Database setup
│   │   │   ├── logging.py         # Logging configuration
│   │   │   └── exceptions.py      # Custom exceptions
│   │   ├── routes/
│   │   │   ├── onboarding.py      # Onboarding endpoints
│   │   │   ├── accounts.py        # Account management
│   │   │   └── inventory.py       # Inventory discovery
│   │   ├── models/                # SQLModel definitions
│   │   ├── repositories/          # Data access layer
│   │   ├── services/              # Business logic
│   │   ├── inventory/             # Inventory module
│   │   │   ├── service_async.py   # Async discovery
│   │   │   ├── cache.py           # Cache layer
│   │   │   └── models_multicloud.py # Cloud models
│   │   └── middleware/            # FastAPI middleware
├── tests/
│   ├── test_inventory_*.py        # Inventory tests
│   ├── test_verification.py       # Onboarding tests
│   └── unit/                      # Unit tests
├── migrations/                    # Alembic migrations
├── .env.example                   # Example config
├── .env                          # Local config (gitignored)
├── pyproject.toml                # Project metadata
├── requirements.txt              # Dependencies
└── README.md                     # Project README
```

## Debugging

### Enable Verbose Logging

```bash
# In .env
LOG_LEVEL=DEBUG
DATABASE_ECHO=true
```

### Debug with VSCode

Create `.vscode/launch.json`:

```json
{
    "version": "0.2.0",
    "configurations": [
        {
            "name": "FastAPI Debug",
            "type": "python",
            "request": "launch",
            "module": "uvicorn",
            "args": [
                "src.main:app",
                "--reload",
                "--host", "0.0.0.0",
                "--port", "8001"
            ],
            "jinja": true,
            "justMyCode": true
        }
    ]
}
```

### Debug with PyCharm

1. Run → Edit Configurations
2. Click + and select Python
3. Script path: `<venv>/bin/uvicorn`
4. Parameters: `src.main:app --reload`
5. Working directory: `/path/to/account-service`

### Interactive Debug Session

```python
# In Python shell
import asyncio
from app.core.database import async_session
from app.repositories import CloudAccountRepository

async def debug():
    async with async_session() as session:
        repo = CloudAccountRepository(session)
        accounts = await repo.list_all()
        print(accounts)

asyncio.run(debug())
```

## Testing with Cloud Credentials

For testing with real AWS/Azure/GCP accounts:

### AWS

```bash
# Set credentials in .env
export AWS_ACCESS_KEY_ID="your-key-id"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_REGION="us-east-1"

# Or use AWS CLI credentials
aws configure
```

### Azure

```bash
# Set credentials in .env
export AZURE_TENANT_ID="your-tenant-id"
export AZURE_CLIENT_ID="your-client-id"
export AZURE_CLIENT_SECRET="your-client-secret"

# Or use Azure CLI
az login
```

### GCP

```bash
# Set credentials in .env
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/credentials.json"
export GCP_PROJECT_ID="your-project-id"

# Or authenticate with gcloud
gcloud auth application-default login
```

## Performance Testing

### Load Testing with Locust

```bash
# Install Locust
pip install locust

# Create locustfile.py
cat > locustfile.py << 'EOF'
from locust import HttpUser, task, between

class AccountServiceUser(HttpUser):
    wait_time = between(1, 5)
    
    @task(1)
    def health(self):
        self.client.get("/health")
    
    @task(3)
    def get_resources(self):
        self.client.get("/api/v1/inventory/accounts/1/resources")
    
    @task(1)
    def get_summary(self):
        self.client.get("/api/v1/inventory/accounts/1/summary")
EOF

# Run load test
locust -f locustfile.py --host=http://localhost:8001 --users 100 --spawn-rate 10
```

### Benchmark Tests

```bash
pytest tests/ --benchmark-only
```

## Troubleshooting

### Issue: "Database is locked"

```bash
# Remove the database file and recreate
rm account_service.db
python -c "import asyncio; from app.core.database import init_db; asyncio.run(init_db())"
```

### Issue: "Port 8001 already in use"

```bash
# Find and kill process
lsof -ti:8001 | xargs kill -9

# Or use a different port
python -m uvicorn src.main:app --port 8002
```

### Issue: "ImportError: No module named 'app'"

```bash
# Ensure you're in the correct directory and venv is activated
source venv/bin/activate
cd /path/to/account-service
```

### Issue: "No credentials available"

```bash
# Either set environment variables or configure credentials
export AWS_PROFILE=your-profile
aws sts get-caller-identity  # Test AWS credentials
```

## Development Workflow

1. **Create feature branch**: `git checkout -b feature/your-feature`
2. **Make changes** and test: `pytest tests/`
3. **Format code**: `black src/`
4. **Run linter**: `flake8 src/`
5. **Commit changes**: `git commit -am "Description"`
6. **Push branch**: `git push origin feature/your-feature`
7. **Create Pull Request** and wait for review

## Useful Commands

```bash
# List all available endpoints
curl http://localhost:8001/docs

# Test specific endpoint with authentication
curl -H "Authorization: Bearer <token>" \
  http://localhost:8001/api/v1/accounts

# Export test data
python -c "
import asyncio
from app.core.database import async_session
from app.repositories import CloudAccountRepository

async def export():
    async with async_session() as session:
        repo = CloudAccountRepository(session)
        accounts = await repo.list_all()
        import json
        print(json.dumps([a.dict() for a in accounts], indent=2))

asyncio.run(export())
"

# Monitor database activity (PostgreSQL)
# In separate terminal:
psql $DATABASE_URL
SELECT * FROM pg_stat_statements ORDER BY mean_time DESC LIMIT 10;

# Check cache statistics
python -c "
from app.inventory.cache import inventory_cache
print(f'Hits: {inventory_cache.hits}')
print(f'Misses: {inventory_cache.misses}')
print(f'Hit rate: {inventory_cache.get_hit_rate() * 100:.2f}%')
"
```

## Next Steps

1. Read [API_DOCUMENTATION.md](API_DOCUMENTATION.md) for API details
2. Check [INVENTORY_API.md](INVENTORY_API.md) for inventory endpoints
3. Review [SECURITY_GUIDE.md](SECURITY_GUIDE.md) for security practices
4. See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for production deployment
