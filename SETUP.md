# Multiservice Setup Guide

## Architecture

Each service is **completely independent** with its own:
- `src/` - Source code
- `requirements.txt` - Dependencies
- `Dockerfile` - Container config
- `.env.example` - Environment template

## Quick Start with Docker

```bash
# Navigate to project root
cd cloud-multiservice

# Build and start all services
docker-compose up --build

# Test services (in another terminal)
curl http://localhost:8000/health  # API Gateway
curl http://localhost:8001/health  # Account Service
curl http://localhost:8002/health  # Auth Service
curl http://localhost:8003/health  # Notification Service
```

## Individual Service Development

### Account Service (example)

```bash
cd account-service
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Run service
uvicorn src.main:app --port 8001 --reload
```

Repeat for other services on ports 8002, 8003, etc.

## Service Dependencies

```
API Gateway (8000)
  ├─ Account Service (8001) [REST calls]
  ├─ Auth Service (8002) [REST calls]
  └─ Notification Service (8003) [REST calls]

Account Service (8001)
  ├─ PostgreSQL (main data)
  └─ Redis (cache/events)

Auth Service (8002)
  └─ Redis (token store)

Notification Service (8003)
  └─ Redis (event queue)
```

## Database Setup

PostgreSQL starts automatically with Docker. To run migrations:

```bash
# Inside container or with local psql
psql -h localhost -U user -d cloud_db
```

## Environment Variables

Each service has `.env.example`. Copy and customize:

```bash
cp api-service/.env.example api-service/.env
cp account-service/.env.example account-service/.env
# etc...
```

## Testing

```bash
# Health checks
curl -i http://localhost:8000/health

# API Gateway root
curl http://localhost:8000/

# Account Service
curl http://localhost:8001/health

# Auth Service
curl http://localhost:8002/health

# Notification Service
curl http://localhost:8003/health
```

## Stopping Services

```bash
docker-compose down

# With volume cleanup
docker-compose down -v
```

## Common Issues

### Port already in use
```bash
# Find and kill process
lsof -i :8000
kill -9 <PID>
```

### Service won't start
```bash
# Check logs
docker-compose logs api-gateway
docker-compose logs account-service
```

### Database connection error
Ensure PostgreSQL is healthy:
```bash
docker-compose ps  # Check health status
```

## Adding New Services

1. Create new folder: `new-service/`
2. Add structure:
   ```
   new-service/
   ├── src/main.py
   ├── src/app/core/config.py
   ├── src/app/core/logging.py
   ├── src/app/middleware/
   ├── Dockerfile
   ├── requirements.txt
   └── .env.example
   ```
3. Update `docker-compose.yml` with new service

## Scaling

To run multiple instances:

```bash
# Scale account service to 3 instances
docker-compose up --scale account-service=3
```

(Note: Each instance needs unique port mapping - configure in docker-compose.yml)
