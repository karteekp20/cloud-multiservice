# Getting Started - Account Service Setup

## System Requirements

Before starting, ensure you have:
- Docker Desktop installed
- Docker Compose installed
- 4GB RAM available
- Ports available: 8001 (API), 5432 (PostgreSQL), 6379 (Redis), 5050 (pgAdmin optional)

**Check installation:**
```bash
docker --version
docker-compose --version
```

---

## Step-by-Step Setup

### Step 1: Clone/Navigate to Project

```bash
cd /path/to/account-service
```

### Step 2: Create Environment File

Copy the default Docker environment configuration:

```bash
make docker-env
# OR manually:
cp .env.docker .env
```

This creates `.env` with database credentials:
- PostgreSQL User: `cloud_user`
- PostgreSQL Password: `cloud_password`
- Database: `cloud_db`

### Step 3: Start Services (Auto-Setup)

```bash
make docker-up
```

This single command will:
1. ✅ Start PostgreSQL (creates database automatically)
2. ✅ Start Redis
3. ✅ Start Account Service
4. ✅ Initialize database tables (automatic via `init_db()`)
5. ✅ Enable hot reload (code changes auto-reload)

**Expected output:**
```
✓ Services started!
Account Service: http://localhost:8001
API Docs: http://localhost:8001/docs
pgAdmin: http://localhost:5050
```

### Step 4: Verify Services are Running

```bash
# Check all services
make docker-ps
# OR
docker-compose ps
```

Expected:
```
NAME                   STATUS
postgres               UP (healthy)
redis                  UP (healthy)
account-service        UP (healthy)
```

### Step 5: Verify API is Working

**Option A: Using curl**
```bash
curl http://localhost:8001/health
# Response: {"status":"healthy","service":"account-service"}
```

**Option B: Using browser**
Open: http://localhost:8001/docs

**Option C: Using Make command**
```bash
make api-health
```

---

## Database Details

### What Happens Automatically

When services start:
1. **PostgreSQL container** starts
2. **Database created** (cloud_db)
3. **Tables created** automatically:
   - `cloud_accounts` - stores AWS/Azure/GCP accounts
   - `onboarding_statuses` - tracks onboarding events
   - `discovered_resources` - stores discovered cloud resources
   - `account_metrics` - stores aggregated statistics
   - `audit_logs` - tracks all changes

### Check Database

**Connect to PostgreSQL:**
```bash
make docker-db
# OR
docker-compose exec postgres psql -U cloud_user -d cloud_db
```

**List tables:**
```sql
\dt
```

**Exit:**
```sql
\q
```

### Database Schema

```
CloudAccount Table
├── id (auto-increment)
├── account_name (e.g., "Production AWS")
├── account_identifier (e.g., "prod-aws-001")
├── provider (aws, azure, gcp)
├── external_account_id (123456789012 for AWS)
├── onboarding_status (initiated, verified, active, revoked)
├── role_arn (AWS only)
├── subscription_id (Azure only)
├── project_id (GCP only)
├── provider_config (JSON - flexible)
└── tags (JSON)

DiscoveredResource Table
├── id (auto-increment)
├── cloud_account_id (FK to CloudAccount)
├── resource_type (ec2_instance, rds_database, s3_bucket, etc.)
├── provider_resource_id (i-12345 for EC2, etc.)
├── resource_name
├── state (running, stopped, etc.)
├── region (us-east-1, etc.)
├── resource_metadata (JSON)
├── estimated_monthly_cost
└── tags (JSON)
```

---

## Testing the API with Database

### Test 1: Create Cloud Account

When you call this API, data is **saved to PostgreSQL**:

```bash
curl -X POST http://localhost:8001/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My Production AWS",
    "account_identifier": "prod-aws-001",
    "contact_email": "admin@company.com",
    "aws_account_number": "123456789012"
  }'
```

**Response:**
```json
{
  "status": "pending",
  "account_id": "fedc1ec6-a708-47ae-ab2b-ac3a3e74260b",
  "onboarding_token": "11b745f1-d471-4578-ba82-7fbd32d8cf2b",
  "external_id": "25faa696-eeae-4dca-80d3-d85fe04eb7df",
  "cloudformation_template": "...",
  "instructions": "..."
}
```

✅ **This account is now saved in PostgreSQL!**

### Test 2: Verify Data in Database

```bash
# Connect to database
make docker-db

# View all accounts
SELECT id, account_name, provider, onboarding_status FROM cloud_accounts;

# Output:
#  id |       account_name      | provider | onboarding_status
# ----+------------------------+----------+-------------------
#   1 | My Production AWS       | aws      | initiated
```

### Test 3: List Accounts via API

```bash
curl http://localhost:8001/api/v1/accounts/
```

**Response:**
```json
{
  "total": 1,
  "accounts": [
    {
      "id": 1,
      "account_name": "My Production AWS",
      "account_identifier": "prod-aws-001",
      "provider": "aws",
      "onboarding_status": "initiated"
    }
  ]
}
```

---

## Common Tasks

### View Logs

```bash
# All services
make docker-logs

# Account Service only
make docker-logs-app

# PostgreSQL only
make docker-logs-db
```

### Run Tests

```bash
# Run all tests
make docker-test

# Run tests with coverage
make docker-test-cov

# Run specific test file
docker-compose run account-service pytest tests/unit/test_models.py -v
```

### Database Backup

```bash
# Backup database
make docker-db-backup

# Creates file: backups/backup_YYYYMMDD_HHMMSS.sql
```

### Database Restore

```bash
# Restore from backup
make docker-db-restore FILE=backups/backup_20250101_120000.sql
```

### Open Bash in Container

```bash
make docker-shell

# You can now run Python commands
python -c "from app.models import CloudAccount; print('Models loaded!')"
```

### Restart Services

```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart postgres
docker-compose restart redis
docker-compose restart account-service
```

### Stop Services (Keep Data)

```bash
make docker-down
# Data persists in volumes
```

### Full Reset (Delete All Data)

```bash
make docker-clean
# Removes containers and volumes
# Next "docker-up" will create fresh database
```

---

## API Endpoints with Database Storage

### Create Account (Stored in DB)
```
POST /api/v1/onboarding/{provider}/initiate
```
✅ Stores in `cloud_accounts` table

### Get Account List (From DB)
```
GET /api/v1/accounts/
```
✅ Reads from `cloud_accounts` table

### Get Single Account (From DB)
```
GET /api/v1/accounts/{account_id}
```
✅ Reads from `cloud_accounts` table

### Get Account Resources (From DB)
```
GET /api/v1/accounts/{account_id}/resources
```
✅ Reads from `discovered_resources` table

### Verify Account (Update Status in DB)
```
POST /api/v1/onboarding/{provider}/verify/{account_id}
```
✅ Updates `cloud_accounts` and `onboarding_statuses` tables

### Revoke Account (Update Status in DB)
```
DELETE /api/v1/onboarding/{provider}/revoke/{account_id}
```
✅ Updates `cloud_accounts` table (soft delete)

---

## Interactive Testing with Swagger UI

Best way to test all endpoints with database:

1. **Open browser:**
   ```
   http://localhost:8001/docs
   ```

2. **Try it out:**
   - Expand endpoint
   - Click "Try it out"
   - Enter parameters
   - Click "Execute"
   - See response

3. **Verify in database:**
   ```bash
   make docker-db
   SELECT * FROM cloud_accounts;
   ```

---

## Troubleshooting

### Issue: Port Already in Use

**Error:** `Port 5432 is already in use`

**Solution:**
```bash
# Find and stop existing container
docker ps | grep postgres
docker stop <container_id>

# OR use different port
export DB_PORT=5433
make docker-up
```

### Issue: Services Won't Start

**Check logs:**
```bash
make docker-logs
```

**Restart:**
```bash
make docker-down
make docker-up
```

### Issue: Database Connection Error

**Test connection:**
```bash
make docker-db
```

**If fails, check:**
```bash
# Are services running?
make docker-ps

# Are they healthy?
docker-compose ps
```

### Issue: API Returns Errors

**Check app logs:**
```bash
make docker-logs-app
```

**Check database:**
```bash
make docker-db
\dt  # list tables
```

---

## Environment Variables Reference

In `.env` file:

```env
# Service Environment
ENVIRONMENT=development
DEBUG=True
SERVER_PORT=8001

# Database
DATABASE_URL=postgresql+asyncpg://cloud_user:cloud_password@postgres:5432/cloud_db
DATABASE_POOL_SIZE=20
DATABASE_ECHO=False

# Redis
REDIS_URL=redis://redis:6379/0

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:8000

# AWS (optional, for real AWS testing)
AWS_ACCOUNT_ID=123456789012
AWS_REGION=us-east-1
```

### Customize Configuration

Edit `.env` before running `make docker-up`:

```env
# Change database password
DB_PASSWORD=my_secure_password

# Change debug mode
DEBUG=False

# Change logging
LOG_LEVEL=DEBUG

# Add CORS origins
CORS_ORIGINS=http://localhost:3000,http://localhost:8000,http://myapp.com
```

---

## Data Flow: From API to Database

```
User Request
    ↓
API Endpoint (FastAPI)
    ↓
Route Handler (e.g., /api/v1/onboarding/aws/initiate)
    ↓
Service Layer (onboarding_strategy.py)
    ↓
Repository Layer (cloud_account_repository.py)
    ↓
SQLAlchemy ORM + SQLModel
    ↓
PostgreSQL Database
    ↓
Returns Response to User
```

**Example: Creating an account**

1. User calls: `POST /api/v1/onboarding/aws/initiate`
2. Request body: `{account_name, account_identifier, ...}`
3. Service layer creates CloudAccount object
4. Repository inserts into database
5. Database returns inserted ID
6. API returns response with account_id
7. ✅ Data is now in PostgreSQL

---

## Next Steps

1. ✅ Run `make docker-up` to start services
2. ✅ Open http://localhost:8001/docs
3. ✅ Create a test account via API
4. ✅ Verify data in database: `make docker-db`
5. ✅ Run tests: `make docker-test`
6. ✅ View logs: `make docker-logs`

---

## Summary

| Task | Command |
|------|---------|
| Start everything | `make docker-up` |
| Stop everything | `make docker-down` |
| View logs | `make docker-logs` |
| Connect to DB | `make docker-db` |
| Run tests | `make docker-test` |
| API Docs | http://localhost:8001/docs |
| Backend Health | http://localhost:8001/health |

**YES - API data is stored in PostgreSQL database!** Every account created via API is saved in the database and can be retrieved.
