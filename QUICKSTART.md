# Quick Start Guide

Get the entire Cloud Account Service running in 5 minutes.

## Prerequisites

- Docker & Docker Compose
- Git (optional)

## 1. Start Services

```bash
# Navigate to project root
cd /home/karteek/Documents/Cloud_Workspace/cloud-multiservice

# Start all services (database, API, UI)
docker-compose -f docker-compose.full.yml up -d
```

Wait for services to be ready:
```bash
docker-compose -f docker-compose.full.yml logs -f
```

You should see all containers running after ~15 seconds.

## 2. Access the Application

- **Frontend UI**: http://localhost:5173
- **API Documentation**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health

## 3. Create Your First Account

1. Open http://localhost:5173 in your browser
2. Navigate to "Accounts" section
3. Click "Add Account" button
4. Fill in the form:
   - Account Name: `My AWS Account`
   - Account Identifier: `aws-prod-001`
   - Contact Email: `admin@example.com`
   - Provider: AWS
   - AWS Account Number: `123456789012`
5. Click "Start Onboarding"

## 4. View Dashboard

Click on Dashboard to see:
- Total accounts count
- Accounts by provider (AWS/Azure/GCP)
- Account status distribution
- Recent account activity

## 5. Stop Services

```bash
# Stop all containers
docker-compose -f docker-compose.full.yml down

# Stop and remove volumes (warning: deletes data)
docker-compose -f docker-compose.full.yml down -v
```

## Common Tasks

### View Logs

```bash
# All services
docker-compose -f docker-compose.full.yml logs -f

# Specific service
docker-compose -f docker-compose.full.yml logs -f account-service-api
docker-compose -f docker-compose.full.yml logs -f account-ui
```

### Access Database

```bash
# Using psql
docker-compose -f docker-compose.full.yml exec postgres \
  psql -U cloud_user -d cloud_accounts

# List tables
\dt

# Exit
\q
```

### Restart Services

```bash
docker-compose -f docker-compose.full.yml restart
```

### Clean up Everything

```bash
# Remove all containers and volumes
docker-compose -f docker-compose.full.yml down -v

# Remove built images
docker image rm account-service:latest account-ui:latest
```

## Local Development (Without Docker)

### Backend

```bash
cd account-service

# Install Python 3.12
# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Start PostgreSQL & Redis separately
# Then run server
uvicorn src.app.main:app --reload
```

### Frontend

```bash
cd account-ui

# Install Node.js 16+
npm install

# Start dev server
npm run dev
```

## Environment Configuration

### Backend Configuration (.env)

```
DATABASE_URL=postgresql://cloud_user:secure_password_123@localhost:5432/cloud_accounts
REDIS_URL=redis://localhost:6379
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### Frontend Configuration (.env)

```
REACT_APP_API_URL=http://localhost:8000
REACT_APP_ENV=development
```

## Troubleshooting

### "Port already in use"
```bash
# Find what's using the port
lsof -i :5173
lsof -i :8000

# Kill the process
kill -9 <PID>
```

### "Connection refused" errors
```bash
# Ensure all services are running
docker-compose -f docker-compose.full.yml ps

# Check logs
docker-compose -f docker-compose.full.yml logs
```

### Database migrations failed
```bash
# Reset database (be careful!)
docker-compose -f docker-compose.full.yml down -v

# Start fresh
docker-compose -f docker-compose.full.yml up -d
```

### UI not loading
```bash
# Check browser console for errors
# Ensure API URL is correct in .env
# Check API is running: curl http://localhost:8000/health
```

## Next Steps

1. **Read Full Documentation**: See [README.md](./README.md)
2. **Setup Guide**: See [SETUP_GUIDE.md](./SETUP_GUIDE.md)
3. **API Documentation**: http://localhost:8000/docs
4. **Backend README**: [account-service/README.md](./account-service/README.md)
5. **Frontend README**: [account-ui/README.md](./account-ui/README.md)

## Project Structure

```
.
├── account-service/           # FastAPI backend
├── account-ui/                # React frontend
├── docker-compose.yml         # Dev setup
├── docker-compose.full.yml    # Full stack setup
├── nginx.conf                 # Nginx configuration
├── README.md                  # Full documentation
├── SETUP_GUIDE.md            # Detailed setup
└── QUICKSTART.md             # This file
```

## API Quick Reference

### Create Account
```bash
curl -X POST http://localhost:8000/accounts \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Test Account",
    "account_identifier": "test-001",
    "contact_email": "test@example.com",
    "provider": "aws",
    "external_account_id": "123456789012"
  }'
```

### List Accounts
```bash
curl http://localhost:8000/accounts
```

### Get Account
```bash
curl http://localhost:8000/accounts/{account_id}
```

### Delete Account
```bash
curl -X DELETE http://localhost:8000/accounts/{account_id}
```

## Performance Tips

1. **Use Firefox/Chrome**: Better dev tools
2. **Enable Redux DevTools**: Frontend state debugging
3. **Check Network Tab**: Monitor API calls
4. **Monitor Resource Usage**: `docker stats`

## Getting Help

- Check existing issues
- Review API docs: http://localhost:8000/docs
- Check service logs
- Review code comments
- Consult SETUP_GUIDE.md

## Success Checklist

- [ ] All containers running
- [ ] Frontend accessible at http://localhost:5173
- [ ] API responding at http://localhost:8000
- [ ] Can create account via UI
- [ ] Can view accounts in dashboard
- [ ] No errors in browser console
- [ ] No errors in service logs

Done! You now have a fully functional cloud account management system. 🚀
