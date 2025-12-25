# Cloud Multi-Service Platform

Enterprise-grade multi-cloud account management system with modern web UI. Manage AWS, Azure, and GCP accounts from a single unified dashboard.

![Architecture](docs/architecture.svg)

## Features

### Core Functionality
- **Multi-Cloud Support**: Seamlessly manage AWS, Azure, and GCP accounts
- **Account Onboarding**: Automated onboarding workflow with CloudFormation/ARM templates
- **Resource Discovery**: Auto-discover and inventory cloud resources
- **Dashboard**: Real-time overview of all accounts and resources
- **Account Verification**: Verify cloud credentials and permissions
- **Audit Logging**: Complete audit trail of all operations

### Technical Features
- **RESTful API**: OpenAPI 3.0 documentation
- **Modern UI**: React 18 with TypeScript and Tailwind CSS
- **Type-Safe**: Full TypeScript support backend and frontend
- **Async Operations**: High-performance async database operations
- **State Management**: Zustand for frontend, Pydantic for backend
- **Security**: JWT authentication, rate limiting, CORS
- **Scalable**: Docker containerization, multi-service architecture

## Project Structure

```
cloud-multiservice/
├── account-service/          # FastAPI backend
│   ├── src/
│   │   ├── app/
│   │   │   ├── main.py
│   │   │   ├── routes/
│   │   │   ├── models/
│   │   │   ├── repositories/
│   │   │   ├── services/
│   │   │   └── core/
│   │   └── tests/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── README.md
│
├── account-ui/               # React frontend
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── store/
│   │   ├── api/
│   │   └── types/
│   ├── Dockerfile
│   ├── package.json
│   └── README.md
│
├── docker-compose.yml        # Development setup
├── docker-compose.full.yml   # Full stack with Nginx
├── nginx.conf                # Reverse proxy configuration
├── SETUP_GUIDE.md           # Detailed setup instructions
└── README.md                # This file
```

## Quick Start

### Prerequisites
- Docker & Docker Compose (recommended)
- Node.js 16+ (for local frontend development)
- Python 3.12 (for local backend development)
- Git

### Option 1: Docker Compose (Easiest)

```bash
# Clone repository
git clone <repo-url>
cd cloud-multiservice

# Start all services
docker-compose -f docker-compose.full.yml up -d

# Access services
# UI: http://localhost:5173
# API: http://localhost:8000
# Docs: http://localhost:8000/docs
```

### Option 2: Local Development

```bash
# Backend
cd account-service
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn src.app.main:app --reload

# Frontend (new terminal)
cd account-ui
npm install
npm run dev
```

See [SETUP_GUIDE.md](./SETUP_GUIDE.md) for detailed instructions.

## Service Endpoints

| Service | Port | Purpose |
|---------|------|---------|
| Frontend UI | 5173 | Web dashboard |
| API | 8000 | REST API |
| Swagger UI | 8000/docs | API documentation |
| PostgreSQL | 5432 | Database |
| Redis | 6379 | Cache |
| Nginx | 80/443 | Reverse proxy |

## API Documentation

Full OpenAPI documentation available at: `http://localhost:8000/docs`

### Key Endpoints

**Accounts**
```
GET    /accounts              - List all accounts
POST   /accounts              - Create account
GET    /accounts/{id}         - Get account details
PUT    /accounts/{id}         - Update account
DELETE /accounts/{id}         - Delete account
```

**Onboarding**
```
POST   /onboard/{provider}    - Initiate onboarding
POST   /accounts/{id}/verify  - Verify account
GET    /onboard/{id}/status   - Get onboarding status
```

**Resources**
```
GET    /accounts/{id}/resources      - List resources
GET    /accounts/{id}/statistics     - Get account statistics
GET    /resources/{id}               - Get resource details
```

**Health**
```
GET    /health        - Health check
GET    /health/db     - Database health
GET    /health/cache  - Cache health
```

## Technology Stack

### Backend
- **Framework**: FastAPI 0.104+
- **Database**: PostgreSQL with SQLModel ORM
- **Cache**: Redis
- **Task Queue**: Celery (optional)
- **Auth**: JWT tokens
- **API Docs**: OpenAPI 3.0 / Swagger

### Frontend
- **Framework**: React 18
- **Language**: TypeScript
- **Styling**: Tailwind CSS
- **State**: Zustand
- **HTTP**: Axios
- **Build**: Vite
- **Icons**: Lucide React

### Infrastructure
- **Containerization**: Docker
- **Orchestration**: Docker Compose / Kubernetes
- **Reverse Proxy**: Nginx
- **CI/CD**: GitHub Actions (optional)

## Configuration

### Environment Variables

#### Backend (.env)
```env
DATABASE_URL=postgresql://user:password@localhost:5432/cloud_accounts
REDIS_URL=redis://localhost:6379
ENVIRONMENT=development
LOG_LEVEL=INFO
AWS_REGION=us-east-1
AWS_ACCOUNT_ID=your-account-id
JWT_SECRET=your-secret-key
```

#### Frontend (.env)
```env
REACT_APP_API_URL=http://localhost:8000
REACT_APP_ENV=development
```

## Database

### Schema
- `cloud_accounts` - Cloud account records
- `onboarding_status` - Onboarding workflow tracking
- `discovered_resources` - Discovered cloud resources
- `account_metrics` - Resource metrics and statistics
- `audit_logs` - Complete audit trail

### Migrations
```bash
cd account-service
alembic upgrade head  # Apply migrations
alembic history       # View migration history
```

## Testing

### Backend
```bash
cd account-service
pytest tests/unit -v                    # Unit tests
pytest tests/unit --cov=src            # With coverage
pytest tests/integration -v            # Integration tests
```

### Frontend
```bash
cd account-ui
npm test                               # Run tests
npm test -- --coverage                 # With coverage
```

## Deployment

### Docker Build
```bash
# Backend
cd account-service
docker build -t account-service:latest .

# Frontend
cd account-ui
docker build -t account-ui:latest .
```

### Kubernetes
```bash
# Create namespace
kubectl create namespace cloud-accounts

# Deploy services
kubectl apply -f k8s/ -n cloud-accounts

# Check status
kubectl get pods -n cloud-accounts
```

### Production Checklist
- [ ] Configure SSL/TLS certificates
- [ ] Set up database backups
- [ ] Enable authentication/authorization
- [ ] Configure logging and monitoring
- [ ] Set up alert rules
- [ ] Review security settings
- [ ] Configure rate limiting
- [ ] Set up CDN for static assets
- [ ] Enable CORS properly
- [ ] Test disaster recovery

## Architecture Diagram

```
┌─────────────────────────────────────────────────┐
│                   Clients (Users)               │
└─────────────┬───────────────────────────────────┘
              │
              ▼
┌─────────────────────────────────────────────────┐
│                 Nginx Reverse Proxy             │
│            (Rate Limiting, SSL/TLS)             │
└──────┬──────────────────────────┬───────────────┘
       │                          │
       ▼                          ▼
  ┌─────────────┐          ┌──────────────┐
  │  React UI   │          │  FastAPI     │
  │  (5173)     │          │  (8000)      │
  └─────────────┘          └──────┬───────┘
                                  │
                   ┌──────────────┼──────────────┐
                   ▼              ▼              ▼
            ┌─────────────┐ ┌──────────┐ ┌─────────┐
            │ PostgreSQL  │ │  Redis   │ │   S3    │
            │  (5432)     │ │ (6379)   │ │ (AWS)   │
            └─────────────┘ └──────────┘ └─────────┘
```

## Monitoring & Logging

### Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f account-service
```

### Health Checks
```bash
curl http://localhost:8000/health
curl http://localhost:8000/health/db
curl http://localhost:8000/health/cache
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## Development Workflow

```bash
# Setup local development
docker-compose up -d postgres redis

# Run migrations
cd account-service
alembic upgrade head

# Start backend (in one terminal)
uvicorn src.app.main:app --reload

# Start frontend (in another terminal)
cd account-ui
npm run dev
```

## Performance Optimization

### Frontend
- Code splitting with React.lazy
- Image optimization
- Caching with service workers
- CDN for static assets

### Backend
- Connection pooling
- Query optimization
- Redis caching
- Async operations
- Index optimization

## Security

- **Authentication**: JWT tokens with configurable expiry
- **Authorization**: Role-based access control (RBAC)
- **Rate Limiting**: Per-endpoint rate limits
- **CORS**: Configurable allowed origins
- **Input Validation**: Pydantic validation
- **SQL Injection**: SQLAlchemy ORM prevents injection
- **HTTPS**: SSL/TLS support in production

## Troubleshooting

### Database Connection
```bash
# Check PostgreSQL
docker logs <postgres-container>
psql -U cloud_user -d cloud_accounts -h localhost
```

### API Issues
```bash
# Check FastAPI logs
docker logs account-service

# Test API
curl http://localhost:8000/health
```

### Frontend Issues
```bash
# Check console
# Clear cache and reinstall
npm install --legacy-peer-deps
npm cache clean --force
```

## Support

- Documentation: See [SETUP_GUIDE.md](./SETUP_GUIDE.md)
- API Docs: http://localhost:8000/docs
- Issues: GitHub Issues
- Discussions: GitHub Discussions

## License

MIT License - See LICENSE file for details

## Roadmap

- [ ] Multi-factor authentication
- [ ] Role-based access control
- [ ] Advanced resource filtering
- [ ] Cost analysis and optimization
- [ ] Compliance checking
- [ ] Custom dashboards
- [ ] Webhook integrations
- [ ] GraphQL API

## Acknowledgments

- Built with FastAPI, React, and modern web technologies
- Database management with SQLModel and Alembic
- UI components inspired by modern SaaS platforms

## Contact

For questions or support:
- Email: support@cloudaccounts.local
- GitHub: github.com/yourorg/cloud-multiservice

---

**Last Updated**: December 2024
**Version**: 1.0.0
