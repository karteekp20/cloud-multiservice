# Cloud Multi-Service Setup Guide

Complete guide to set up the entire cloud account management system with UI.

## Overview

This project consists of:
- **Backend**: Account Service (FastAPI) on port 8000
- **Frontend**: React UI on port 5173
- **Database**: PostgreSQL
- **Cache**: Redis

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 16+ (for local development)
- Git

### Option 1: Docker Compose (Recommended)

```bash
# Navigate to the project root
cd /home/karteek/Documents/Cloud_Workspace/cloud-multiservice

# Build and start all services
docker-compose -f docker-compose.full.yml up -d

# View logs
docker-compose -f docker-compose.full.yml logs -f

# Stop services
docker-compose -f docker-compose.full.yml down
```

### Option 2: Local Development

#### Backend Setup

```bash
cd account-service

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env

# Update .env with your settings
# DATABASE_URL=postgresql://user:password@localhost:5432/cloud_accounts
# REDIS_URL=redis://localhost:6379

# Run migrations
alembic upgrade head

# Start server
uvicorn src.app.main:app --reload
```

#### Frontend Setup

```bash
cd account-ui

# Install dependencies
npm install

# Create .env file
cp .env.example .env

# Update if needed
# REACT_APP_API_URL=http://localhost:8000

# Start development server
npm run dev
```

## Service URLs

| Service | URL | Purpose |
|---------|-----|---------|
| Frontend UI | http://localhost:5173 | Web dashboard |
| API | http://localhost:8000 | Backend API |
| API Docs | http://localhost:8000/docs | Swagger UI |
| PostgreSQL | localhost:5432 | Database |
| Redis | localhost:6379 | Cache |

## Configuration

### Environment Variables

#### Account Service (.env)
```
DATABASE_URL=postgresql://user:password@localhost:5432/cloud_accounts
REDIS_URL=redis://localhost:6379
ENVIRONMENT=development
LOG_LEVEL=INFO
AWS_REGION=us-east-1
AWS_ACCOUNT_ID=your-account-id
```

#### Account UI (.env)
```
REACT_APP_API_URL=http://localhost:8000
REACT_APP_ENV=development
```

## Database Setup

### Initialize Database

```bash
cd account-service

# Create migration
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head

# View migrations
alembic history
```

### Database Schema

The system includes tables for:
- `cloud_accounts` - Main account records
- `discovered_resources` - Cloud resources
- `onboarding_status` - Onboarding tracking
- `account_metrics` - Resource metrics
- `audit_logs` - Activity logs

## Testing

### Backend Tests

```bash
cd account-service

# Run all tests
python -m pytest tests/

# Run specific test file
python -m pytest tests/unit/test_models.py

# Run with coverage
python -m pytest --cov=src tests/
```

### Frontend Tests

```bash
cd account-ui

# Run tests
npm test

# Run with coverage
npm test -- --coverage
```

## API Integration

The UI communicates with the API via axios. Key endpoints:

### Accounts
- `GET /accounts` - List accounts
- `POST /accounts` - Create account
- `GET /accounts/{id}` - Get account
- `PUT /accounts/{id}` - Update account
- `DELETE /accounts/{id}` - Delete account

### Onboarding
- `POST /onboard/{provider}` - Start onboarding
- `POST /accounts/{id}/verify` - Verify account

### Resources
- `GET /accounts/{id}/resources` - List resources
- `GET /accounts/{id}/statistics` - Get statistics

## Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL is running
docker ps | grep postgres

# View database logs
docker logs account-service-db

# Connect to database
psql -U cloud_user -d cloud_accounts -h localhost
```

### API Not Responding

```bash
# Check if API is running
docker logs account-service-api

# Test API health
curl http://localhost:8000/health

# View Swagger docs
open http://localhost:8000/docs
```

### Frontend Issues

```bash
# Clear cache and reinstall
cd account-ui
rm -rf node_modules package-lock.json
npm install

# Check API connection in browser console
```

## Production Deployment

### Docker Images

```bash
# Build backend image
cd account-service
docker build -t account-service:latest .

# Build frontend image
cd account-ui
docker build -t account-ui:latest .

# Push to registry
docker tag account-service:latest your-registry/account-service:latest
docker push your-registry/account-service:latest
```

### Kubernetes Deployment

Use the provided Helm charts or manifests:

```bash
# Create namespace
kubectl create namespace cloud-accounts

# Deploy with Helm
helm install account-service ./helm/account-service -n cloud-accounts

# Check deployment
kubectl get pods -n cloud-accounts
```

## Monitoring & Logging

### View Logs

```bash
# All services
docker-compose -f docker-compose.full.yml logs -f

# Specific service
docker-compose -f docker-compose.full.yml logs -f account-service

# Frontend only
docker-compose -f docker-compose.full.yml logs -f account-ui
```

### Health Checks

```bash
# API health
curl http://localhost:8000/health

# Database
curl http://localhost:8000/health/db

# Redis
curl http://localhost:8000/health/cache
```

## Performance Optimization

### Frontend
- Run production build: `npm run build`
- Serve with CDN
- Enable caching headers

### Backend
- Use connection pooling
- Enable query caching with Redis
- Use async operations

## Security

- Store secrets in environment variables
- Use HTTPS in production
- Enable CORS properly
- Implement rate limiting
- Use strong database passwords
- Regular security updates

## Support

For issues or questions:
1. Check logs: `docker-compose logs -f service-name`
2. Review error messages
3. Check API documentation: `http://localhost:8000/docs`
4. Review code comments and README files

## Next Steps

1. Configure AWS credentials for onboarding
2. Set up Azure/GCP credentials (optional)
3. Customize UI branding
4. Configure email notifications
5. Set up backup strategy
6. Configure monitoring and alerts
