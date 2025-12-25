# Cloud Multiservice Project - Documentation Index

## Quick Navigation

### 🚀 Getting Started
- **[README.md](README.md)** - Project overview and features
- **[SETUP.md](SETUP.md)** - Installation and quick start
- **[STRUCTURE.txt](STRUCTURE.txt)** - Visual project structure

### 📐 Architecture & Design
- **[ARCHITECTURE.md](ARCHITECTURE.md)** - System architecture and design patterns
- **[DEVELOPMENT.md](DEVELOPMENT.md)** - Development workflow and best practices

### 📦 Services

#### API Gateway (Port 8000)
- Entry point for all client requests
- Routes to appropriate microservices
- Minimal dependencies, easy to scale
- **Files:** `api-service/src/main.py`

#### Account Service (Port 8001)
- Cloud account management (CRUD)
- Database: PostgreSQL
- Cache: Redis
- **Files:** `account-service/src/main.py`

#### Auth Service (Port 8002)
- Authentication & authorization
- JWT token management
- Cache: Redis
- **Files:** `auth-service/src/main.py`

#### Notification Service (Port 8003)
- Email and Slack notifications
- Event-driven architecture
- Cache: Redis
- **Files:** `notification-service/src/main.py`

#### Shared Library
- Common models and exceptions
- Reusable utilities
- **Files:** `shared-lib/src/shared/`

### 🛠️ Scripts
- **scripts/start.sh** - Start all services
- **scripts/stop.sh** - Stop all services
- **scripts/logs.sh** - View service logs

### 📄 Configuration
- **.env.example** - Root environment template
- **docker-compose.yml** - Docker orchestration
- **Dockerfile** - Service containerization (in each service)
- **requirements.txt** - Python dependencies (in each service)

## File Organization

```
cloud-multiservice/
├── API Gateway        → api-service/
├── Account Service    → account-service/
├── Auth Service       → auth-service/
├── Notification       → notification-service/
├── Shared Code        → shared-lib/
├── Automation         → scripts/
├── Database/Cache     → docker-compose.yml
└── Documentation      → *.md files
```

## Quick Start

### 1. Start Services
```bash
cd cloud-multiservice
./scripts/start.sh
```

### 2. Test Health
```bash
curl http://localhost:8000/health
```

### 3. View Logs
```bash
docker-compose logs -f
```

### 4. Stop Services
```bash
./scripts/stop.sh
```

## Development

### Single Service Development
See [DEVELOPMENT.md](DEVELOPMENT.md) → "Local Development Workflow" → "Option 2"

### Full System Integration
See [DEVELOPMENT.md](DEVELOPMENT.md) → "Local Development Workflow" → "Option 1"

### Adding Features
See [DEVELOPMENT.md](DEVELOPMENT.md) → "Code Structure"

## Deployment

### Docker Compose (Development)
```bash
docker-compose up --build
```

### Docker Compose (Production)
Update `.env` files with production values, then:
```bash
docker-compose -f docker-compose.yml up -d
```

### Kubernetes (Future)
- Create `k8s/` directory with manifests
- Deploy services independently
- Use ConfigMaps for configuration
- Use Secrets for sensitive data

## Troubleshooting

### Port Conflicts
See [DEVELOPMENT.md](DEVELOPMENT.md) → "Debugging" → "Port Conflicts"

### Database Errors
See [DEVELOPMENT.md](DEVELOPMENT.md) → "Troubleshooting" → "Database errors"

### Service Won't Start
See [DEVELOPMENT.md](DEVELOPMENT.md) → "Troubleshooting" → "Service won't start"

## Key Concepts

### Service Independence
- Each service has its own codebase
- Own dependencies
- Own database schema
- Deployed independently
- **No circular dependencies**

### Async Architecture
- FastAPI with async/await
- Async database driver (asyncpg)
- Async Redis client (aioredis)
- Non-blocking operations

### Structured Logging
- JSON formatted logs
- Correlation ID tracking
- Timestamps and stack traces
- Easily parseable by log aggregators

### Microservice Communication
- **Sync:** HTTP REST between services
- **Async:** Event-driven via Redis (future)

## Common Tasks

| Task | Command |
|------|---------|
| Start all services | `./scripts/start.sh` |
| Stop all services | `./scripts/stop.sh` |
| View all logs | `docker-compose logs -f` |
| View service logs | `docker-compose logs -f account-service` |
| Develop service | `cd account-service && uvicorn src.main:app --reload` |
| Run tests | `docker-compose exec account-service pytest` |
| Access database | `psql -h localhost -U user -d cloud_db` |
| Access Redis | `redis-cli -h localhost` |

## Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| Framework | FastAPI | 0.109.0 |
| Server | Uvicorn | 0.27.0 |
| Language | Python | 3.11+ |
| Database | PostgreSQL | 16 |
| Cache/Queue | Redis | 7 |
| ORM | SQLModel | 0.0.14 |
| Container | Docker | Latest |
| Orchestration | Docker Compose | 3.8+ |

## API Endpoints (When Implemented)

### API Gateway (8000)
- `GET /` - Health & status
- `GET /health` - Health check

### Account Service (8001)
- `GET /api/v1/accounts` - List accounts
- `POST /api/v1/accounts` - Create account
- `GET /api/v1/accounts/{id}` - Get account
- `PUT /api/v1/accounts/{id}` - Update account
- `DELETE /api/v1/accounts/{id}` - Delete account

### Auth Service (8002)
- `POST /api/v1/auth/login` - Login (future)
- `POST /api/v1/auth/logout` - Logout (future)
- `POST /api/v1/auth/validate` - Validate token (future)

### Notification Service (8003)
- `POST /api/v1/notifications/send` - Send notification (future)
- `GET /api/v1/notifications/{id}` - Get notification (future)

## Environment Variables

### Global (Root .env)
- `ENVIRONMENT` - dev/staging/prod
- `DEBUG` - true/false
- `POSTGRES_*` - Database credentials
- `REDIS_*` - Redis connection

### Per Service (Service .env)
- Service-specific ports
- Service-specific configuration
- External API keys/URLs
- Provider credentials

See `.env.example` files for templates.

## Contributing

### Code Style
- Black for formatting
- isort for imports
- mypy for type checking

### Testing
- Unit tests in `tests/unit/`
- Integration tests in `tests/integration/`
- Run with `pytest`

### Git Workflow
1. Create feature branch
2. Make changes
3. Write/update tests
4. Format code
5. Push and create PR

## Performance & Scaling

### Horizontal Scaling
- All services are stateless
- Easy to run multiple instances
- Use load balancer for distribution
- Redis shares state if needed

### Optimization Tips
- Use connection pooling (already configured)
- Cache frequently accessed data (Redis)
- Use async/await for I/O
- Index database columns properly

## Monitoring & Observability

### Logging
- Structured JSON logs
- Correlation IDs for tracing
- Log aggregation ready

### Metrics (Future)
- Prometheus metrics
- Custom application metrics
- Request latency tracking

### Tracing (Future)
- OpenTelemetry integration
- Distributed tracing
- Service dependency mapping

## Support & Resources

### Internal Docs
- ARCHITECTURE.md - Design details
- DEVELOPMENT.md - How to develop
- README.md - Project overview

### External Links
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLModel Documentation](https://sqlmodel.tiangolo.com/)
- [Docker Documentation](https://docs.docker.com/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Redis Documentation](https://redis.io/documentation)

## Changelog

### v0.1.0 (Initial)
- ✓ Project scaffolding
- ✓ Service templates (4 services)
- ✓ Docker Compose setup
- ✓ Shared library foundation
- ✓ Logging & correlation tracking
- ✓ Error handling framework

### v0.2.0 (Planned)
- Account Service CRUD
- JWT Authentication
- Database models & migrations
- Repository pattern
- Event bus (Redis Pub/Sub)
- Inter-service communication

### v0.3.0 (Planned)
- Integration tests
- Circuit breaker pattern
- Rate limiting
- Prometheus metrics
- OpenTelemetry tracing

### v0.4.0 (Planned)
- Kubernetes manifests
- CI/CD pipeline (GitHub Actions)
- API Gateway routing logic
- User management service
- Audit logging

---

**Last Updated:** December 19, 2024  
**Project Root:** `/home/karteek/Documents/Cloud_Workspace/cloud-multiservice`
