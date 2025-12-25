# Compliance Module - Implementation Guide

## Quick Start (5 minutes)

### 1. Add Module to Main Application

Edit `src/main.py`:

```python
from fastapi import FastAPI
from src.app.compliance.routes import router as compliance_router

app = FastAPI(
    title="Account Service",
    description="Multi-cloud account management with compliance"
)

# Include compliance router
app.include_router(compliance_router)

# Health check
@app.get("/health")
async def health():
    return {"status": "ok"}
```

### 2. Initialize Database

```bash
cd /home/karteek/Documents/Cloud_Workspace/cloud-multiservice/account-service

# Create migration for compliance tables
alembic revision --autogenerate -m "Add compliance and vulnerability tables"

# Run migration
alembic upgrade head
```

### 3. Set Environment Variables

Create `.env`:

```bash
# LLM Configuration
ANTHROPIC_API_KEY=sk-ant-xxxxx  # Get from https://console.anthropic.com
LLM_MODEL=claude-3-5-sonnet-20241022

# Database
DATABASE_URL=postgresql://user:password@localhost/compliance_db

# Compliance Config
COMPLIANCE_ASSESSMENT_TIMEOUT=600  # seconds
COMPLIANCE_CACHE_TTL=86400  # 24 hours
```

### 4. Test the Module

```bash
# Start application
uvicorn src.main:app --reload

# Test compliance check
curl -X POST http://localhost:8000/api/v1/compliance/check \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "framework": "hipaa",
    "query": "Check HIPAA compliance",
    "regions": ["us-east-1"]
  }'

# Test vulnerability scan
curl -X POST http://localhost:8000/api/v1/compliance/vulnerabilities/scan \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "asset_types": ["EC2", "RDS", "S3"]
  }'

# Test AI search
curl -X POST http://localhost:8000/api/v1/compliance/search \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "query": "Which HIPAA controls are failing?",
    "framework": "hipaa"
  }'
```

---

## Step-by-Step Implementation

### Phase 1: Database Setup (Day 1)

#### Step 1: Create Migration File

```bash
cd migrations/versions

# Create new migration
alembic revision --autogenerate -m "Add compliance tables"
```

#### Step 2: Verify Generated Migration

Check `migrations/versions/xxxx_add_compliance_tables.py`:

```python
def upgrade():
    # Create tables
    op.create_table(
        'compliance_controls',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('control_id', sa.String(), nullable=False),
        sa.Column('framework', sa.String(), nullable=False),
        # ... more columns
        sa.PrimaryKeyConstraint('id')
    )
    # ... create other tables

def downgrade():
    op.drop_table('compliance_controls')
    # ... drop other tables
```

#### Step 3: Run Migration

```bash
alembic upgrade head
```

### Phase 2: Service Integration (Day 1-2)

#### Step 1: Register in App Initialization

Edit `src/app/__init__.py`:

```python
from src.app.compliance import (
    ComplianceControl,
    ComplianceAssessment,
    Vulnerability,
)

# Make models available
__all__ = [
    'ComplianceControl',
    'ComplianceAssessment',
    'Vulnerability',
]
```

#### Step 2: Add to Database Session

Edit `src/app/core/database.py`:

```python
from src.app.compliance.models import (
    ComplianceControl,
    ComplianceAssessment,
    Vulnerability,
    VulnerabilityTrend,
    RiskAssessmentCell,
    ComplianceAgentTask,
)

# Models are automatically discovered by SQLModel
```

#### Step 3: Configure LLM

Create `src/app/compliance/config.py`:

```python
import os
from typing import Optional

class ComplianceConfig:
    """Compliance module configuration"""
    
    ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
    LLM_MODEL = os.getenv("LLM_MODEL", "claude-3-5-sonnet-20241022")
    
    ASSESSMENT_TIMEOUT = int(os.getenv("COMPLIANCE_ASSESSMENT_TIMEOUT", "600"))
    CACHE_TTL = int(os.getenv("COMPLIANCE_CACHE_TTL", "86400"))
    
    # Framework configurations
    FRAMEWORKS = [
        "hipaa",
        "pci_dss",
        "soc2",
        "iso27001",
        "gdpr",
        "ccpa",
        "dpdpa",
        "lgpd",
        "iso42001"
    ]
    
    # Severity levels
    SEVERITY_LEVELS = ["critical", "high", "medium", "low"]
    
    # Regions by framework
    REGIONAL_FRAMEWORKS = {
        "gdpr": ["eu-west-1", "eu-central-1"],
        "ccpa": ["us-west-1"],
        "dpdpa": ["ap-south-1"],
        "lgpd": ["sa-east-1"]
    }

config = ComplianceConfig()
```

### Phase 3: API Integration (Day 2-3)

#### Step 1: Register Routes in Main App

Edit `src/main.py`:

```python
from fastapi import FastAPI
from contextlib import asynccontextmanager
from src.app.core.database import create_db_and_tables
from src.app.compliance.routes import router as compliance_router

# Startup/shutdown events
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    create_db_and_tables()
    print("✓ Database initialized")
    print("✓ Compliance module loaded")
    
    yield
    
    # Shutdown
    print("✓ Shutting down")

app = FastAPI(
    title="Account Service with Compliance",
    description="Multi-cloud account management with compliance, vulnerability, and risk assessment",
    version="1.0.0",
    lifespan=lifespan
)

# Include routers
app.include_router(compliance_router)

# Documentation
app.openapi_url = "/api/openapi.json"
app.docs_url = "/api/docs"
app.redoc_url = "/api/redoc"
```

#### Step 2: Add Dependency Injection

```python
from fastapi import Depends
from sqlmodel import Session
from src.app.core.database import get_session
from src.app.compliance.service import ComplianceService

async def get_compliance_service(session: Session = Depends(get_session)) -> ComplianceService:
    return ComplianceService(session)
```

#### Step 3: Test All Endpoints

```bash
# Start in development mode
uvicorn src.main:app --reload --port 8000

# Run tests
pytest tests/compliance/ -v
```

### Phase 4: Frontend Integration (Day 3-5)

#### Step 1: Create Dashboard Components

For React/Vue.js frontend:

```typescript
// src/components/compliance/ComplianceDashboard.tsx
import { useEffect, useState } from 'react';
import { api } from '@/services/api';

export function ComplianceDashboard({ accountId }: { accountId: string }) {
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const data = await api.get(`/compliance/dashboard/compliance/${accountId}`);
        setDashboard(data);
      } finally {
        setLoading(false);
      }
    };

    fetchDashboard();
    const interval = setInterval(fetchDashboard, 3600000); // Refresh hourly

    return () => clearInterval(interval);
  }, [accountId]);

  if (loading) return <LoadingSpinner />;

  return (
    <div className="compliance-dashboard">
      <h1>Compliance Dashboard</h1>
      
      {/* KPI Cards */}
      <KPICards data={dashboard} />
      
      {/* Charts */}
      <RadarChart data={dashboard.hipaa_safeguards} />
      <DonutChart data={dashboard.controls_status} />
      <HeatmapChart data={dashboard.risk_matrix} />
      
      {/* Findings */}
      <FindingsTable findings={dashboard.critical_findings} />
    </div>
  );
}
```

#### Step 2: Create API Client

```typescript
// src/services/compliance.api.ts
export const complianceAPI = {
  // Compliance checks
  runComplianceCheck: (accountId: string, framework: string) =>
    api.post(`/compliance/check`, { account_id: accountId, framework }),
  
  getAssessments: (accountId: string) =>
    api.get(`/compliance/assessments/${accountId}`),
  
  // Vulnerabilities
  runVulnerabilityAssessment: (accountId: string) =>
    api.post(`/compliance/vulnerabilities/scan`, { account_id: accountId }),
  
  getVulnerabilities: (accountId: string, severity?: string) =>
    api.get(`/compliance/vulnerabilities/${accountId}`, { severity }),
  
  // Search
  searchSecurityIssues: (accountId: string, query: string) =>
    api.post(`/compliance/search`, { account_id: accountId, query }),
  
  // Dashboards
  getComplianceDashboard: (accountId: string) =>
    api.get(`/compliance/dashboard/compliance/${accountId}`),
  
  getVulnerabilityDashboard: (accountId: string) =>
    api.get(`/compliance/dashboard/vulnerabilities/${accountId}`),
};
```

#### Step 3: Create Visualization Components

```typescript
// src/components/charts/RadarChart.tsx
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from 'recharts';

export function HIPAARadarChart({ data }) {
  return (
    <ResponsiveContainer width="100%" height={400}>
      <RadarChart data={data}>
        <PolarGrid />
        <PolarAngleAxis dataKey="safeguard" />
        <PolarRadiusAxis angle={90} domain={[0, 100]} />
        <Radar 
          name="HIPAA Safeguards"
          dataKey="percentage"
          stroke="#3B82F6"
          fill="#3B82F6"
          fillOpacity={0.6}
        />
      </RadarChart>
    </ResponsiveContainer>
  );
}
```

### Phase 5: Testing (Day 5)

#### Step 1: Unit Tests

Create `tests/compliance/test_models.py`:

```python
import pytest
from src.app.compliance.models import ComplianceControl, ComplianceFramework, RiskLevel

def test_create_compliance_control(session):
    """Test creating a compliance control"""
    control = ComplianceControl(
        control_id="HIPAA-001",
        framework=ComplianceFramework.HIPAA,
        title="Administrative Safeguards",
        description="Test",
        requirement="Test requirement",
        status="implemented",
        risk_level=RiskLevel.LOW
    )
    session.add(control)
    session.commit()
    
    assert control.control_id == "HIPAA-001"
    assert control.framework == ComplianceFramework.HIPAA
```

#### Step 2: Integration Tests

Create `tests/compliance/test_service.py`:

```python
import pytest
from src.app.compliance.service import ComplianceService
from src.app.compliance.schemas import ComplianceCheckRequestSchema

@pytest.mark.asyncio
async def test_hipaa_compliance_check(session):
    """Test HIPAA compliance assessment"""
    service = ComplianceService(session)
    
    request = ComplianceCheckRequestSchema(
        account_id="test-account",
        framework="hipaa",
        query="Test HIPAA check"
    )
    
    response = await service.run_compliance_check(request)
    
    assert response.status == "completed"
    assert response.assessment is not None
    assert 0 <= response.assessment.score <= 100
```

#### Step 3: API Tests

Create `tests/compliance/test_routes.py`:

```python
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_run_compliance_check():
    """Test compliance check API"""
    response = client.post(
        "/api/v1/compliance/check",
        json={
            "account_id": "test-account",
            "framework": "hipaa",
            "query": "Test compliance check"
        }
    )
    
    assert response.status_code == 200
    assert response.json()["status"] in ["completed", "pending"]

def test_run_vulnerability_scan():
    """Test vulnerability scan API"""
    response = client.post(
        "/api/v1/compliance/vulnerabilities/scan",
        json={
            "account_id": "test-account",
            "asset_types": ["EC2"]
        }
    )
    
    assert response.status_code == 200
    assert "vulnerabilities" in response.json()
```

#### Step 4: Run Tests

```bash
# Run all compliance tests
pytest tests/compliance/ -v --cov=src/app/compliance

# Run specific test
pytest tests/compliance/test_service.py::test_hipaa_compliance_check -v

# Run with logging
pytest tests/compliance/ -v -s
```

### Phase 6: Deployment (Day 6)

#### Step 1: Create Docker Configuration

Update `Dockerfile`:

```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY pyproject.toml poetry.lock ./

# Install Python dependencies
RUN pip install poetry && poetry install --no-dev

# Copy application
COPY src/ ./src/
COPY migrations/ ./migrations/

# Run migrations and start app
CMD ["sh", "-c", "alembic upgrade head && uvicorn src.main:app --host 0.0.0.0 --port 8000"]
```

#### Step 2: Create Kubernetes Deployment

Create `k8s/compliance-deployment.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: account-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: account-service
  template:
    metadata:
      labels:
        app: account-service
    spec:
      containers:
      - name: app
        image: account-service:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: compliance-secrets
              key: database-url
        - name: ANTHROPIC_API_KEY
          valueFrom:
            secretKeyRef:
              name: compliance-secrets
              key: anthropic-api-key
        resources:
          requests:
            memory: "512Mi"
            cpu: "250m"
          limits:
            memory: "1Gi"
            cpu: "500m"
```

#### Step 3: Deploy

```bash
# Build image
docker build -t account-service:latest .

# Push to registry
docker push registry.example.com/account-service:latest

# Deploy to Kubernetes
kubectl apply -f k8s/compliance-deployment.yaml

# Verify deployment
kubectl get pods -l app=account-service
kubectl logs -l app=account-service
```

---

## Configuration Reference

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `ANTHROPIC_API_KEY` | Required | Claude API key |
| `LLM_MODEL` | claude-3-5-sonnet-20241022 | LLM to use |
| `DATABASE_URL` | Required | PostgreSQL connection URL |
| `COMPLIANCE_ASSESSMENT_TIMEOUT` | 600 | Assessment timeout (seconds) |
| `COMPLIANCE_CACHE_TTL` | 86400 | Cache TTL (seconds) |
| `LOG_LEVEL` | INFO | Logging level |

### Database Configuration

```python
# src/app/core/database.py
from sqlmodel import create_engine, SQLModel, Session

DATABASE_URL = os.getenv("DATABASE_URL")

engine = create_engine(
    DATABASE_URL,
    echo=False,
    pool_size=20,
    max_overflow=0,
    pool_pre_ping=True,
    connect_args={
        "server_settings": {
            "application_name": "account-service"
        }
    }
)

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
```

---

## Monitoring and Logging

### Key Metrics to Monitor

```python
# src/app/compliance/monitoring.py
from prometheus_client import Counter, Histogram, Gauge

# Counters
compliance_checks_total = Counter(
    'compliance_checks_total',
    'Total compliance checks',
    ['framework', 'status']
)

vulnerability_scans_total = Counter(
    'vulnerability_scans_total',
    'Total vulnerability scans',
    ['severity']
)

# Histograms
assessment_duration_seconds = Histogram(
    'assessment_duration_seconds',
    'Assessment duration in seconds',
    ['framework']
)

# Gauges
vulnerabilities_open = Gauge(
    'vulnerabilities_open',
    'Open vulnerabilities by severity',
    ['severity']
)
```

### Logging Configuration

```python
# src/app/core/logging.py
import logging
from logging.handlers import RotatingFileHandler

logger = logging.getLogger("compliance")
logger.setLevel(logging.INFO)

# File handler
fh = RotatingFileHandler("logs/compliance.log", maxBytes=10485760, backupCount=5)
fh.setLevel(logging.INFO)

# Console handler
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)

# Formatter
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
fh.setFormatter(formatter)
ch.setFormatter(formatter)

logger.addHandler(fh)
logger.addHandler(ch)
```

---

## Troubleshooting

### Common Issues

**Issue: LLM API Key Not Found**
```
Error: ANTHROPIC_API_KEY not configured
```
Solution: Set environment variable
```bash
export ANTHROPIC_API_KEY="sk-ant-xxxxx"
```

**Issue: Database Connection Error**
```
Error: could not connect to server
```
Solution: Check PostgreSQL connection string
```bash
# Test connection
psql $DATABASE_URL -c "SELECT 1"
```

**Issue: Timeout During Assessment**
```
Error: Compliance assessment timed out after 600 seconds
```
Solution: Increase timeout
```bash
export COMPLIANCE_ASSESSMENT_TIMEOUT=1200
```

---

## Support Resources

- **API Documentation**: http://localhost:8000/api/docs
- **Module Documentation**: COMPLIANCE_MODULE.md
- **UI Components**: COMPLIANCE_UI_COMPONENTS.md
- **Issues**: Check logs in `logs/compliance.log`
