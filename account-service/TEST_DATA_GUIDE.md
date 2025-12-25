# Test Data Setup Guide

This guide explains how to add test data to your local database for development and testing the Inventory UI.

## Quick Start

### 1. Run the Seed Script

```bash
cd /home/karteek/Documents/Cloud_Workspace/cloud-multiservice/account-service

# Activate virtual environment
source venv/bin/activate

# Run the seed script
python scripts/seed_test_data.py
```

### 2. What Gets Created

The seed script creates:

**Cloud Account:**
- Name: `Test AWS Account`
- Identifier: `test-aws-001`
- AWS Account ID: `123456789012`
- Status: `ACTIVE`

**EC2 Instances (3 total):**
1. `web-server-01` - Running in us-east-1a (t3.medium)
2. `app-server-01` - Running in us-east-1b (t3.large)
3. `dev-server-01` - Stopped in us-west-2a (t3.small)

**S3 Buckets (3 total):**
1. `test-app-data-prod` - Production data bucket (us-east-1)
2. `test-app-logs` - Logging bucket (us-east-1)
3. `test-backup-archive` - Backup archive (us-west-2)

**RDS Databases (2 total):**
1. `prod-postgres-01` - PostgreSQL 14.7 (us-east-1)
2. `dev-mysql-01` - MySQL 8.0.32 (us-west-2)

**Generic Resources:**
- 8 `DiscoveredResource` entries for inventory summary aggregation

## Start the Services

### Backend (Account Service)

```bash
cd /home/karteek/Documents/Cloud_Workspace/cloud-multiservice/account-service

source venv/bin/activate
python -m uvicorn src.app.main:app --reload --port 8001
```

The service will be available at: `http://localhost:8001`
- OpenAPI Docs: `http://localhost:8001/docs`
- ReDoc: `http://localhost:8001/redoc`

### Frontend (Web UI)

In another terminal:

```bash
cd /home/karteek/Documents/Cloud_Workspace/cloud-multiservice/cloud-web-ui

npm install  # if needed
npm run dev
```

The frontend will be available at: `http://localhost:5173` (or the port shown)

## View Test Data in Web UI

1. Open the web UI in your browser
2. Navigate to **Inventory** from the sidebar (📦 icon)
3. Select **"Test AWS Account"** from the account dropdown
4. Explore the tabs:
   - **Summary**: View statistics about your resources
   - **Compute**: See EC2 instances
   - **Storage**: View S3 buckets
   - **Databases**: See RDS instances
   - **Network**: View network resources
   - **All Resources**: See everything

## Testing Features

### Filter Resources

Use the filter panel to filter by:
- Resource type (compute, storage, database, network)
- Cloud provider (AWS, Azure, GCP)
- State (running, stopped, pending, error)
- Region (us-east-1, us-west-2, eu-west-1, ap-southeast-1)

### View Resource Details

Click the **Details** button on any resource to see:
- Resource ID
- Type and provider
- Region and availability zone
- Tags
- Metadata and configuration

### Trigger Sync

Click the **Sync Inventory** button to trigger an inventory discovery (for testing async behavior).

## Reset Test Data

### Option 1: Clear Database File (SQLite)

```bash
rm account_service.db
python scripts/seed_test_data.py
```

### Option 2: Recreate from Scratch

```bash
# Remove the database
rm account_service.db

# Rerun the seed script
python scripts/seed_test_data.py
```

## Available API Endpoints

Test these endpoints directly with curl or Postman:

```bash
# Get all accounts
curl http://localhost:8001/api/v1/accounts

# Get account resources
curl http://localhost:8001/api/v1/accounts/1/resources

# Get inventory summary
curl http://localhost:8001/api/v1/inventory/accounts/1/summary

# Get compute resources
curl http://localhost:8001/api/v1/inventory/accounts/1/compute

# Get storage resources
curl http://localhost:8001/api/v1/inventory/accounts/1/storage

# Get databases
curl http://localhost:8001/api/v1/inventory/accounts/1/databases

# Get EC2 instances
curl http://localhost:8001/api/v1/inventory/accounts/1/ec2

# Get S3 buckets
curl http://localhost:8001/api/v1/inventory/accounts/1/s3

# Trigger inventory sync
curl -X POST http://localhost:8001/api/v1/inventory/accounts/1/sync
```

## Database Schema

The test data is stored in SQLite (development) or PostgreSQL (production):

**Tables Created:**
- `cloud_accounts` - Cloud account information
- `discovered_resources` - Generic resources
- `ec2_instances` - AWS EC2 instances (specialized)
- `s3_buckets` - AWS S3 buckets (specialized)
- `rds_instances` - AWS RDS databases

## Customizing Test Data

To add or modify test data, edit `scripts/seed_test_data.py`:

1. Add new instances/buckets in the appropriate section
2. Run the script again
3. Delete the database file first if you want to clear old data

Example: Add a new EC2 instance:

```python
EC2Instance(
    cloud_account_id=account_id,
    instance_id="i-custom123456789",
    instance_name="custom-server",
    instance_type="t3.xlarge",
    state=ResourceState.RUNNING,
    region="us-east-1",
    availability_zone="us-east-1a",
    # ... other fields
)
```

## Troubleshooting

### Database Already Exists

If you see "Test data already exists", the database still has the old data. Delete it:

```bash
rm account_service.db
python scripts/seed_test_data.py
```

### Port Already in Use

If port 8001 is busy:
```bash
python -m uvicorn src.app.main:app --reload --port 8002
```

Then update the frontend API URL if needed.

### Database Connection Issues

Ensure the database file path is correct:
- SQLite: `./account_service.db` (relative to working directory)
- Check `.env` file for `DATABASE_URL`

## Next Steps

- Test filtering and search functionality
- Test resource detail modal
- Test pagination (if implemented)
- Test inventory sync trigger
- Explore the OpenAPI docs at `/docs`
