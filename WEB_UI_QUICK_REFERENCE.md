# Cloud Web UI - Quick Reference

## Before & After

```
BEFORE                          AFTER
account-ui/ ────────────────▶ cloud-web-ui/
├─ Specific to accounts        ├─ Works with all services
├─ Single service endpoint      ├─ Multiple service URLs
└─ Limited to account ops       └─ Supports: accounts, auth, notifications, etc.
```

## Service URLs

| Service | Port | Environment Variable |
|---------|------|----------------------|
| API Gateway | 8000 | `REACT_APP_API_GATEWAY_URL` |
| Account Service | 8001 | `REACT_APP_ACCOUNT_SERVICE_URL` |
| Auth Service | 8002 | `REACT_APP_AUTH_SERVICE_URL` |
| Notification Service | 8003 | `REACT_APP_NOTIFICATION_SERVICE_URL` |

## Start Services

```bash
# All services
cd cloud-multiservice
docker-compose up -d

# Just web UI
cd cloud-web-ui
npm install
npm run dev  # http://localhost:5173
```

## Access Points

```
Web UI:        http://localhost:3000
API Gateway:   http://localhost:8000
Account:       http://localhost:8001
Auth:          http://localhost:8002
Notifications: http://localhost:8003
Database:      localhost:5433 (user/password)
Redis:         localhost:6380
```

## Configuration Files

| File | Purpose | Location |
|------|---------|----------|
| `.env.example` | Environment variables template | `cloud-web-ui/` |
| `docker-compose.yml` | Container orchestration | Root |
| `package.json` | Dependencies & build scripts | `cloud-web-ui/` |
| `README.md` | Documentation | `cloud-web-ui/` |

## Key Features

✅ **Account Management**
- View/create/delete accounts
- Track onboarding status
- Verify with CloudFormation

✅ **Resource Discovery**
- EC2, S3, RDS, VPCs
- Resource counts
- Last sync times

✅ **Multi-Service Dashboard**
- Accounts
- Onboarding
- Verification
- Resources
- Status tracking

✅ **Extensible Architecture**
- Add admin dashboard
- Add cost management
- Add compliance tools
- Add monitoring

## Common Commands

```bash
# Start all services
docker-compose up -d

# Check status
docker-compose ps

# View logs
docker-compose logs cloud-web-ui
docker-compose logs account-service

# Stop all services
docker-compose down

# Rebuild image
docker-compose build cloud-web-ui

# SSH into container
docker exec -it cloud-web-ui sh

# Check environment variables
docker exec cloud-web-ui env | grep REACT_APP
```

## API Examples

### List Accounts
```bash
curl http://localhost:8000/api/v1/accounts
```

### Create Account
```bash
curl -X POST http://localhost:8000/api/v1/accounts \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "My AWS",
    "account_identifier": "aws-001",
    "contact_email": "admin@example.com",
    "provider": "aws"
  }'
```

### Initiate Onboarding
```bash
curl -X POST http://localhost:8001/api/v1/onboarding/aws/initiate \
  -H "Content-Type: application/json" \
  -d '{
    "account_name": "Production",
    "account_identifier": "prod-001",
    "contact_email": "admin@example.com",
    "aws_account_number": "123456789012"
  }'
```

### Verify Account
```bash
curl -X POST http://localhost:8001/api/v1/onboarding/aws/verify/{token} \
  -H "Content-Type: application/json" \
  -d '{
    "aws_role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole",
    "external_id": "..."
  }'
```

## Troubleshooting

**Issue**: Web UI won't load
```bash
# Check if container is running
docker ps | grep cloud-web-ui

# View logs
docker logs cloud-web-ui

# Rebuild and restart
docker-compose up -d --build cloud-web-ui
```

**Issue**: API calls failing
```bash
# Check service connectivity
docker exec cloud-web-ui ping api-gateway

# Check environment variables
docker exec cloud-web-ui env | grep REACT_APP

# Check network
docker network ls
docker network inspect cloud-multiservice_cloud_network
```

**Issue**: Port already in use
```yaml
# Edit docker-compose.yml
ports:
  - "3001:3000"  # Use 3001 instead of 3000
```

## Environment Setup

### Local Development
```bash
# Create .env file
cd cloud-web-ui
cp .env.example .env

# Update if needed
REACT_APP_API_GATEWAY_URL=http://localhost:8000
REACT_APP_ACCOUNT_SERVICE_URL=http://localhost:8001
```

### Docker Compose
```bash
# Automatically set in docker-compose.yml
REACT_APP_API_GATEWAY_URL=http://api-gateway:8000
REACT_APP_ACCOUNT_SERVICE_URL=http://account-service:8001
```

### Production
```bash
# Use proper domain names
REACT_APP_API_GATEWAY_URL=https://api.example.com
REACT_APP_ACCOUNT_SERVICE_URL=https://account.example.com
```

## Documentation Files

| File | Purpose | Read Time |
|------|---------|-----------|
| `cloud-web-ui/README.md` | UI setup & features | 15 min |
| `WEB_UI_MIGRATION.md` | Migration details | 10 min |
| `WEB_UI_RENAME_SUMMARY.md` | Complete summary | 20 min |
| `docker-compose.yml` | Service definitions | 5 min |

## Next Steps

1. **Start Services**
   ```bash
   docker-compose up -d
   ```

2. **Access UI**
   - Open: http://localhost:3000

3. **Test Functionality**
   - Create account
   - Initiate onboarding
   - Verify account

4. **Extend UI**
   - Add admin dashboard
   - Add cost management
   - Add compliance tools

## Support

**For questions about:**
- **Setup**: See `cloud-web-ui/README.md`
- **Migration**: See `WEB_UI_MIGRATION.md`
- **Architecture**: See `docker-compose.yml`
- **Account operations**: See `account-service/API_DOCUMENTATION.md`
- **Verification**: See `account-service/VERIFICATION_IMPLEMENTATION.md`

---

**Last Updated**: 2025-12-21
**Status**: ✅ Ready to Use
**Version**: 1.0
