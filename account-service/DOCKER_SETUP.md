# Docker Setup for Account Service

## Quick Start

### 1. Using docker-compose (Recommended)

**Start everything (PostgreSQL + Redis + Account Service):**
```bash
# Copy env file
cp .env.docker .env

# Start services
docker-compose up -d

# View logs
docker-compose logs -f account-service

# Stop services
docker-compose down
```

**Access:**
- Account Service: http://localhost:8001
- API Docs: http://localhost:8001/docs
- pgAdmin: http://localhost:5050 (admin@example.com / admin)

### 2. Individual Service Management

**Start only database & Redis:**
```bash
docker-compose up -d postgres redis
```

**Start account service in the background:**
```bash
docker-compose up -d account-service
```

**Run one-off command (migrations, tests):**
```bash
docker-compose run account-service pytest tests/
docker-compose run account-service alembic upgrade head
```

**Execute shell in container:**
```bash
docker-compose exec account-service /bin/bash
```

## Services

### PostgreSQL (postgres:16-alpine)
- **Image:** postgres:16-alpine
- **Port:** 5432
- **User:** cloud_user
- **Password:** cloud_password
- **Database:** cloud_db
- **Data Volume:** postgres_data (persists between restarts)
- **Health Check:** Enabled
- **Init Script:** `docker/init-db.sql`

**Connection String (from service):**
```
postgresql+asyncpg://cloud_user:cloud_password@postgres:5432/cloud_db
```

**Connection String (from host):**
```
postgresql+asyncpg://cloud_user:cloud_password@localhost:5432/cloud_db
```

### Redis (redis:7-alpine)
- **Image:** redis:7-alpine
- **Port:** 6379
- **Data Volume:** redis_data (persists between restarts)
- **Health Check:** Enabled
- **AOF Persistence:** Enabled

**Connection String (from service):**
```
redis://redis:6379/0
```

**Connection String (from host):**
```
redis://localhost:6379/0
```

### Account Service
- **Build:** Dockerfile (multi-stage)
- **Base Image:** python:3.12-slim
- **Port:** 8001
- **Reload Mode:** Hot reload on code changes
- **Health Check:** Enabled
- **Volume Mounts:**
  - `./src:/app/src` - Live code reload
  - `./tests:/app/tests` - Test access

**Environment Variables:**
All configured via .env.docker file (automatically loaded)

## Environment Configuration

### Default .env.docker
```env
ENVIRONMENT=development
DEBUG=True

# Database
DATABASE_URL=postgresql+asyncpg://cloud_user:cloud_password@postgres:5432/cloud_db
DATABASE_POOL_SIZE=20

# Redis
REDIS_URL=redis://redis:6379/0

# Logging
LOG_LEVEL=INFO
```

### Custom Configuration
Edit `.env.docker` before running `docker-compose up`

### Environment Variable Override
```bash
# Override specific variables
DEBUG=False DB_USER=myuser docker-compose up
```

## Database Operations

### Initialize Database (Auto)
Tables are created automatically on service startup via `init_db()` in main.py

### Manual Database Operations

**Connect to PostgreSQL:**
```bash
docker-compose exec postgres psql -U cloud_user -d cloud_db
```

**Run migrations with Alembic:**
```bash
docker-compose run account-service alembic upgrade head
```

**Create new migration:**
```bash
docker-compose run account-service alembic revision --autogenerate -m "description"
```

**View migrations:**
```bash
docker-compose run account-service alembic history
```

**Backup database:**
```bash
docker-compose exec postgres pg_dump -U cloud_user -d cloud_db > backup.sql
```

**Restore database:**
```bash
docker-compose exec -T postgres psql -U cloud_user -d cloud_db < backup.sql
```

### pgAdmin (Optional)
Start with profile:
```bash
docker-compose --profile dev up
```

Access: http://localhost:5050
- Email: admin@example.com
- Password: admin

**Add PostgreSQL connection:**
1. Go to pgAdmin
2. Servers → Register → Server
3. Name: account-service
4. Host: postgres
5. Port: 5432
6. Maintenance Database: cloud_db
7. Username: cloud_user
8. Password: cloud_password

## Testing in Docker

**Run all tests:**
```bash
docker-compose run account-service pytest tests/ -v
```

**Run specific test file:**
```bash
docker-compose run account-service pytest tests/unit/test_models.py -v
```

**Run with coverage:**
```bash
docker-compose run account-service pytest tests/ --cov=app --cov-report=html
```

**Watch mode (requires pytest-watch):**
```bash
docker-compose run account-service ptw tests/
```

## Application Logs

**View all logs:**
```bash
docker-compose logs -f
```

**View service logs:**
```bash
docker-compose logs -f account-service
docker-compose logs -f postgres
docker-compose logs -f redis
```

**View last 100 lines:**
```bash
docker-compose logs --tail 100
```

## Networking

All services are connected via `account-service-network` bridge network.

**Internal DNS:**
- PostgreSQL: postgres:5432
- Redis: redis:6379
- Account Service: account-service:8001

**From host machine:**
- PostgreSQL: localhost:5432
- Redis: localhost:6379
- Account Service: localhost:8001

## Volume Management

**List volumes:**
```bash
docker volume ls | grep account
```

**Inspect volume:**
```bash
docker volume inspect account-service_postgres_data
```

**Remove volume:**
```bash
docker volume rm account-service_postgres_data
```

**Clear all data (reset):**
```bash
docker-compose down -v  # -v removes volumes
docker-compose up -d
```

## Performance Tuning

### PostgreSQL
Edit `docker-compose.yml`:
```yaml
postgres:
  command:
    - "postgres"
    - "-c"
    - "max_connections=200"
    - "-c"
    - "shared_buffers=256MB"
    - "-c"
    - "effective_cache_size=1GB"
```

### Redis
Edit `docker-compose.yml`:
```yaml
redis:
  command:
    - redis-server
    - "--maxmemory=512mb"
    - "--maxmemory-policy=allkeys-lru"
```

### Account Service
Edit `docker-compose.yml`:
```yaml
account-service:
  environment:
    DATABASE_POOL_SIZE: 50  # Increase connection pool
    REDIS_POOL_SIZE: 20
```

## Troubleshooting

### Service won't start
```bash
# Check service health
docker-compose ps

# View logs
docker-compose logs account-service

# Restart service
docker-compose restart account-service
```

### Database connection error
```bash
# Check PostgreSQL is healthy
docker-compose exec postgres pg_isready

# Check connection string in .env
cat .env | grep DATABASE_URL

# Verify DNS resolution
docker-compose exec account-service ping postgres
```

### Port already in use
```bash
# Find process using port
lsof -i :5432  # for PostgreSQL
lsof -i :6379  # for Redis
lsof -i :8001  # for Account Service

# Change port in .env or docker-compose.yml
# Then restart services
```

### Need to rebuild image
```bash
# Rebuild (if dependencies changed)
docker-compose build --no-cache account-service

# Then restart
docker-compose up -d account-service
```

## Production Deployment

For production, use environment-specific overrides:

**docker-compose.prod.yml:**
```yaml
version: '3.9'

services:
  postgres:
    image: postgres:16-alpine
    # ... (same as development)
    restart: always
    environment:
      POSTGRES_PASSWORD: ${SECURE_DB_PASSWORD}  # Use strong password
  
  redis:
    restart: always
  
  account-service:
    restart: always
    environment:
      ENVIRONMENT: production
      DEBUG: False
      # Other production settings
```

**Deploy:**
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## API Testing (with running containers)

**Health check:**
```bash
curl http://localhost:8001/health
```

**List supported providers:**
```bash
curl http://localhost:8001/api/v1/onboarding/providers/supported
```

**Initiate AWS onboarding:**
```bash
curl -X POST http://localhost:8001/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Production AWS",
    "account_identifier": "prod-aws-001",
    "contact_email": "admin@company.com",
    "aws_account_number": "123456789012"
  }'
```

**Interactive API docs:**
Open http://localhost:8001/docs in browser

## Development Workflow

1. **Start services:**
   ```bash
   docker-compose up -d
   ```

2. **Edit code:**
   - Code changes in `src/` are hot-reloaded
   - View changes immediately at http://localhost:8001

3. **Run tests:**
   ```bash
   docker-compose run account-service pytest tests/ -v
   ```

4. **Check logs:**
   ```bash
   docker-compose logs -f account-service
   ```

5. **Database queries:**
   ```bash
   docker-compose exec postgres psql -U cloud_user -d cloud_db
   ```

6. **Stop services:**
   ```bash
   docker-compose down
   ```
