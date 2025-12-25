# Web UI Service Rename - Migration Guide

## Summary
Renamed `account-ui` → `cloud-web-ui` to make it a generic web interface for all cloud services (accounts, auth, notifications, etc.), not just account-specific.

## What Changed

### 1. Service Directory
```
Before: account-ui/
After:  cloud-web-ui/
```

### 2. Docker Compose (Root Level)
```yaml
# Before
services:
  account-ui:
    container_name: cloud-account-ui
    context: ./account-ui
    environment:
      REACT_APP_API_URL: http://account-service:8001

# After
services:
  cloud-web-ui:
    container_name: cloud-web-ui
    context: ./cloud-web-ui
    environment:
      REACT_APP_API_GATEWAY_URL: http://api-gateway:8000
      REACT_APP_ACCOUNT_SERVICE_URL: http://account-service:8001
      REACT_APP_AUTH_SERVICE_URL: http://auth-service:8002
      REACT_APP_NOTIFICATION_SERVICE_URL: http://notification-service:8003
      REACT_APP_API_URL: http://api-gateway:8000
    depends_on:
      - api-gateway
      - account-service
      - auth-service
```

### 3. Package.json
```json
{
  "name": "account-service-ui"  → "cloud-web-ui"
  "description": "Cloud Account Service UI"  → "Cloud Web UI - Multi-cloud account, onboarding & management dashboard"
}
```

### 4. Environment Variables
```
REACT_APP_API_URL (single endpoint)
↓
REACT_APP_API_GATEWAY_URL (main gateway)
REACT_APP_ACCOUNT_SERVICE_URL (account service)
REACT_APP_AUTH_SERVICE_URL (auth service)
REACT_APP_NOTIFICATION_SERVICE_URL (notification service)
REACT_APP_API_URL (defaults to gateway)
```

### 5. Documentation
- Updated README.md with new service architecture
- Added service URLs documentation
- Updated API endpoints with `/api/v1/` prefix
- Added verification endpoint examples
- Updated Docker commands

## Directory Structure

```
cloud-multiservice/
├── account-service/
│   ├── src/
│   ├── tests/
│   └── docker-compose.yml
├── cloud-web-ui/          ← RENAMED FROM account-ui
│   ├── src/
│   ├── package.json       ← UPDATED
│   ├── .env.example       ← UPDATED
│   ├── README.md          ← UPDATED
│   └── Dockerfile
├── docker-compose.yml     ← UPDATED SERVICE DEFINITION
├── docker-compose.full.yml
└── [other services]
```

## Running the Services

### Start All Services
```bash
cd cloud-multiservice
docker-compose up -d
```

Services available at:
- **Web UI**: http://localhost:3000
- **API Gateway**: http://localhost:8000
- **Account Service**: http://localhost:8001
- **Auth Service**: http://localhost:8002
- **Notification Service**: http://localhost:8003
- **Database**: localhost:5433
- **Redis**: localhost:6380

### Start Just Web UI (for development)
```bash
cd cloud-web-ui
npm install
npm run dev
```

Available at: http://localhost:5173

### Build Docker Image
```bash
docker build -t cloud-web-ui:latest ./cloud-web-ui
```

## Configuration

### Local Development (.env)
```bash
cp cloud-web-ui/.env.example cloud-web-ui/.env

# Update if services are on different ports
REACT_APP_API_GATEWAY_URL=http://localhost:8000
REACT_APP_ACCOUNT_SERVICE_URL=http://localhost:8001
REACT_APP_AUTH_SERVICE_URL=http://localhost:8002
REACT_APP_NOTIFICATION_SERVICE_URL=http://localhost:8003
```

### Docker Compose Environment
Environment variables are set in `docker-compose.yml` for container networking

## API Integration

### Before
```javascript
// Single service endpoint
const API = process.env.REACT_APP_API_URL // http://account-service:8001
```

### After
```javascript
// Multiple service endpoints
const API_GATEWAY = process.env.REACT_APP_API_GATEWAY_URL // http://api-gateway:8000
const ACCOUNT_API = process.env.REACT_APP_ACCOUNT_SERVICE_URL // http://account-service:8001
const AUTH_API = process.env.REACT_APP_AUTH_SERVICE_URL // http://auth-service:8002

// Route to appropriate service
export const initializeAxios = () => {
  // Account operations
  axios.defaults.baseURL = API_GATEWAY // Use gateway by default
}
```

## Features Supported

Now the UI can handle:

✅ **Account Management**
- Create, read, update, delete accounts
- Onboard AWS/Azure/GCP accounts
- Verify accounts with CloudFormation
- Track onboarding/verification status

✅ **Resource Discovery**
- View discovered EC2, S3, RDS, VPCs
- Monitor resource counts
- Track last sync times

✅ **Authentication** (via Auth Service)
- User login/logout
- Session management
- JWT token handling

✅ **Notifications** (via Notification Service)
- Real-time status updates
- Alerts for account events
- Onboarding completion notifications

✅ **Multi-Service Dashboard**
- Unified interface for all cloud operations
- Cross-service status tracking
- Integrated workflows

## Migration Checklist

- [x] Rename directory: `account-ui` → `cloud-web-ui`
- [x] Update `docker-compose.yml` service definition
- [x] Update service name: `account-ui` → `cloud-web-ui`
- [x] Update container name: `cloud-account-ui` → `cloud-web-ui`
- [x] Update context path: `./account-ui` → `./cloud-web-ui`
- [x] Update volume mount path: `./account-ui/src` → `./cloud-web-ui/src`
- [x] Add all service URL environment variables
- [x] Update dependencies (depends_on: api-gateway, account-service, auth-service)
- [x] Update `package.json` name and description
- [x] Update `.env.example` with all service URLs
- [x] Update `README.md` with new architecture
- [x] Update Docker image name and port documentation

## Backward Compatibility

No breaking changes to existing functionality:
- Same React + TypeScript stack
- Same UI components and styling
- Same state management approach
- Same API client pattern

Just now accepts multiple service endpoints instead of a single endpoint.

## Future Enhancements

The new structure supports:
1. **Additional service integrations** - Cost management, compliance, etc.
2. **Federated authentication** - Auth service integration
3. **Real-time notifications** - WebSocket notifications service
4. **Multi-tenant support** - Organization management
5. **Admin dashboard** - System-wide operations

## Troubleshooting

### Services not reachable from UI container
Check Docker Compose service networking:
```bash
docker network ls
docker network inspect cloud-multiservice_cloud_network
```

### API calls failing
Verify environment variables in running container:
```bash
docker exec cloud-web-ui env | grep REACT_APP
```

### Port conflicts
If port 3000 is already in use:
```yaml
# In docker-compose.yml
ports:
  - "3001:3000"  # Use 3001 instead
```

## Support

For questions about:
- **Account operations**: See `account-service/API_DOCUMENTATION.md`
- **Verification**: See `account-service/VERIFICATION_IMPLEMENTATION.md`
- **UI components**: See `cloud-web-ui/README.md`
- **Architecture**: See `cloud-multiservice/docker-compose.yml`

---

**Status**: ✅ Migration Complete
**Service Name**: cloud-web-ui
**Version**: 1.0
**Updated**: 2025-12-21
