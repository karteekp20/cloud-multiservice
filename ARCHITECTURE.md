# Architecture Overview

## Service Isolation

Each service is completely independent:

```
cloud-multiservice/
│
├── api-service/              # API Gateway
│   ├── src/
│   │   ├── main.py          # FastAPI entry point
│   │   └── app/
│   │       ├── core/        # Config, logging
│   │       └── middleware/  # Correlation, errors
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── account-service/          # Account Management
│   ├── src/
│   │   ├── main.py
│   │   └── app/
│   │       ├── core/
│   │       ├── middleware/
│   │       ├── models/      # SQLModel definitions
│   │       ├── repositories/# Data access
│   │       └── services/    # Business logic
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── auth-service/             # Authentication
│   ├── src/
│   │   ├── main.py
│   │   └── app/
│   │       ├── core/
│   │       └── middleware/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── notification-service/     # Notifications
│   ├── src/
│   │   ├── main.py
│   │   └── app/
│   │       ├── core/
│   │       └── middleware/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── shared-lib/               # Shared Code
│   ├── src/shared/
│   │   ├── models.py        # Pydantic models
│   │   ├── exceptions.py    # Custom exceptions
│   │   └── __init__.py
│   └── setup.py
│
├── docker-compose.yml        # Orchestration
├── README.md                 # Project docs
├── SETUP.md                  # Setup instructions
└── ARCHITECTURE.md           # This file
```

## Communication Patterns

### Synchronous (HTTP REST)
```
Client
  ↓
API Gateway (8000)
  ├─→ Account Service (8001)
  ├─→ Auth Service (8002)
  └─→ Notification Service (8003)
```

### Asynchronous (Event-driven with Redis)
```
Service A → Redis (publish) → Service B (subscribe)
```

## Port Mapping

| Service | Port | Database | Cache |
|---------|------|----------|-------|
| API Gateway | 8000 | - | - |
| Account | 8001 | PostgreSQL | Redis |
| Auth | 8002 | - | Redis |
| Notification | 8003 | - | Redis |
| PostgreSQL | 5432 | - | - |
| Redis | 6379 | - | - |

## Dependencies

### Direct Dependencies
```
API Gateway → Account, Auth, Notification
Account → PostgreSQL, Redis
Auth → Redis
Notification → Redis
```

### No Circular Dependencies
✓ Services can be started in any order
✓ Services can be redeployed independently
✓ Services can scale independently

## Database Schema

Services own their data:

```
cloud_db (Shared PostgreSQL)
├── accounts              (Account Service)
│   ├── id
│   ├── name
│   ├── provider
│   ├── account_number
│   └── status
└── [Future tables]
```

## Scaling Strategy

### Horizontal Scaling
- Run multiple instances of each service behind load balancer
- API Gateway can distribute requests
- Stateless design enables easy scaling

### Example: 3 Account Service Instances
```
Load Balancer
├─ Account Service 1 (8001)
├─ Account Service 2 (8011)
└─ Account Service 3 (8021)
   ↓ (All share)
   PostgreSQL + Redis
```

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI + Uvicorn |
| Language | Python 3.11 |
| Database | PostgreSQL 16 |
| Cache/Queue | Redis 7 |
| ORM | SQLModel (Pydantic + SQLAlchemy) |
| Async | asyncio, aioredis |
| Logging | JSON structured logs |
| Containerization | Docker + Docker Compose |

## Development Workflow

1. **Develop locally** in service folder
2. **Test independently** with local .env
3. **Integrate with Docker** using docker-compose
4. **Deploy** with docker-compose or K8s

## Future Enhancements

- [ ] API Gateway routing logic
- [ ] Account CRUD endpoints
- [ ] JWT authentication endpoints
- [ ] Notification event handlers
- [ ] Inter-service communication (HTTP client)
- [ ] Database migrations (Alembic)
- [ ] Integration tests
- [ ] Kubernetes manifests
- [ ] CI/CD pipeline
