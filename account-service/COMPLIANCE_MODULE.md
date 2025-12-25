# Compliance and Vulnerability Management Module

## Overview

This module provides comprehensive compliance assessments, vulnerability management, and AI-powered security analysis for cloud accounts. It supports multiple compliance frameworks and uses agentic AI for automated assessments.

## Features

### 1. Compliance Assessments

#### Supported Frameworks

| Framework | Region | Focus | Key Controls |
|-----------|--------|-------|--------------|
| **HIPAA** | USA | Healthcare data protection | Technical, Physical, Administrative Safeguards |
| **PCI-DSS** | Global | Payment card data security | 12 requirements |
| **SOC2** | Global | Service organization controls | Security, Availability, Processing Integrity, Confidentiality, Privacy |
| **ISO 27001** | Global | Information security management | 114 controls |
| **GDPR** | Europe/Global | EU citizen data protection | Data minimization, consent, right to be forgotten |
| **CCPA** | California, USA | California resident data rights | Consumer rights, data disclosure, opt-out |
| **DPDPA** | India | Digital personal data protection | Consent framework, data security, retention |
| **LGPD** | Brazil | Brazilian resident data protection | Consent, data processing, user rights |
| **ISO 42001** | Global | AI Management System | Transparency, ethics, bias testing, human oversight |

### 2. Vulnerability Assessment

Detects and tracks:
- **Misconfigurations**: Public access, insecure protocols, weak encryption
- **Unencrypted Data**: Databases, storage, backups without encryption
- **IAM Issues**: Excessive permissions, policy misconfigurations
- **API Security**: Insecure endpoints, missing authentication
- **Compliance Impact**: Which frameworks are affected by each vulnerability

### 3. Risk Assessment

5x5 Risk Matrix (Likelihood × Impact):
- **Likelihood**: 1 (Unlikely) to 5 (Almost Certain)
- **Impact**: 1 (Minimal) to 5 (Catastrophic)
- Threat categorization and examples
- Risk heat mapping

### 4. AI-Powered Security Search

Natural language queries for security analysis:

**Examples:**
```
"Which HIPAA controls are currently failing in our AWS production environment?"
"Generate a SOC 2 readiness report for the last 30 days."
"Do we have any unencrypted databases in our India region that violate DPDPA?"
"Show me all critical IAM permission issues in our GCP environment"
"What cloud misconfigurations affect PCI-DSS compliance?"
```

### 5. Dashboard Visualizations

#### Compliance Dashboard
- **Radar Chart**: HIPAA Safeguards balance (Technical, Physical, Administrative)
- **Donut Chart**: Control status breakdown (Implemented, In-Progress, Not Started)
- **Heatmap**: 5x5 Risk assessment matrix
- **Framework Scores**: Real-time compliance scores for all frameworks

#### Vulnerability Dashboard
- **Stacked Bar Chart**: Severity breakdown (Critical, High, Medium, Low) by Department
- **Line Chart**: Remediation burndown trend over time
- **Histogram**: Vulnerability aging distribution (0-30, 30-60, 60-90, 90-180, 180+ days)
- **Summary Metrics**: Total counts, remediation rates, average age

## Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      API Routes                              │
│          /api/v1/compliance/check                           │
│          /api/v1/compliance/vulnerabilities/scan            │
│          /api/v1/compliance/search                          │
│          /api/v1/compliance/dashboard/*                     │
└──────────────────┬──────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────┐
│                  Service Layer                               │
│  ├─ ComplianceService (assessments)                         │
│  ├─ VulnerabilityService (scanning)                         │
│  ├─ SecuritySearchService (AI search)                       │
│  └─ DashboardService (visualizations)                       │
└──────────────────┬──────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────┐
│              Agentic AI Framework                            │
│  ├─ HIPAAComplianceAgent                                    │
│  ├─ PCIDSSComplianceAgent                                   │
│  ├─ SOC2ComplianceAgent                                     │
│  ├─ RegulatoryComplianceAgent (GDPR, CCPA, DPDPA, LGPD)    │
│  ├─ AIComplianceAgent (ISO 42001, EU AI Act)               │
│  ├─ VulnerabilityAssessmentAgent                            │
│  └─ SecuritySearchAgent                                      │
└──────────────────┬──────────────────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────────────────┐
│                Database Layer                                │
│  ├─ ComplianceControl (controls definition)                 │
│  ├─ ComplianceAssessment (assessment results)               │
│  ├─ Vulnerability (detected vulnerabilities)                │
│  ├─ VulnerabilityTrend (historical trends)                  │
│  ├─ RiskAssessmentCell (risk matrix cells)                  │
│  ├─ ComplianceAgentTask (task tracking)                     │
│  └─ AIComplianceConfig (AI compliance settings)             │
└─────────────────────────────────────────────────────────────┘
```

### Agentic AI Workflow

Each compliance framework has a dedicated agent that:

1. **Analyze**: Examines cloud resources and configurations
2. **Evaluate**: Assesses against control requirements
3. **Score**: Calculates compliance percentage
4. **Report**: Generates findings and recommendations

```
Input: ComplianceCheckRequest
  ↓
[Framework-specific Agent]
  ├─ Gather cloud resources
  ├─ Load compliance rules
  ├─ Evaluate each control
  ├─ Identify gaps
  ├─ Calculate score
  └─ Generate findings
  ↓
Output: ComplianceAssessment + Controls + Recommendations
```

## API Reference

### Compliance Check

**POST** `/api/v1/compliance/check`

```json
{
  "account_id": "aws-prod-001",
  "framework": "hipaa",
  "query": "Check HIPAA compliance for our AWS production environment",
  "regions": ["us-east-1", "us-west-2"],
  "depth": "comprehensive"
}
```

**Response:**
```json
{
  "task_id": "task-123",
  "account_id": "aws-prod-001",
  "framework": "hipaa",
  "status": "completed",
  "assessment": {
    "assessment_id": "assess-456",
    "score": 78.5,
    "risk_rating": "medium",
    "total_controls": 42,
    "implemented_controls": 33,
    "in_progress_controls": 6,
    "not_started_controls": 3,
    "findings": [...],
    "recommendations": [...]
  }
}
```

### Vulnerability Assessment

**POST** `/api/v1/compliance/vulnerabilities/scan`

```json
{
  "account_id": "aws-prod-001",
  "asset_types": ["EC2", "RDS", "S3"],
  "regions": ["us-east-1"],
  "include_misconfigurations": true,
  "include_iam_issues": true,
  "include_encryption_checks": true
}
```

**Response:**
```json
{
  "task_id": "task-789",
  "account_id": "aws-prod-001",
  "status": "completed",
  "vulnerabilities": [
    {
      "vuln_id": "MISC-0001",
      "asset_type": "S3",
      "asset_name": "prod-config-bucket",
      "title": "S3 bucket allows public access",
      "severity": "critical",
      "remediation_steps": "Block all public access"
    }
  ],
  "summary": {
    "critical": 2,
    "high": 5,
    "medium": 12,
    "low": 8,
    "total": 27
  }
}
```

### Security AI Search

**POST** `/api/v1/compliance/search`

```json
{
  "account_id": "aws-prod-001",
  "query": "Which HIPAA controls are failing in production?",
  "framework": "hipaa",
  "search_type": "compliance"
}
```

**Response:**
```json
{
  "task_id": "search-101",
  "query": "Which HIPAA controls are failing in production?",
  "results": [
    {
      "type": "compliance_control",
      "id": "HIPAA-003",
      "title": "Technical Safeguards - Encryption",
      "relevance": 0.95
    }
  ],
  "confidence_score": 87.5,
  "actionable_insights": [
    "Your AWS RDS databases lack encryption at rest",
    "Enable encryption immediately to achieve HIPAA compliance"
  ]
}
```

### Compliance Dashboard

**GET** `/api/v1/compliance/dashboard/compliance/{account_id}`

Returns comprehensive compliance data:
- Framework-specific assessments
- HIPAA safeguard metrics (for radar chart)
- Control status breakdown (for donut chart)
- Risk assessment matrix (for heatmap)
- Critical findings
- Pending controls

### Vulnerability Dashboard

**GET** `/api/v1/compliance/dashboard/vulnerabilities/{account_id}`

Returns vulnerability data:
- Severity breakdown by department (stacked bar chart)
- Remediation trend (line chart)
- Vulnerability aging (histogram)
- Summary counts
- Remediation metrics

### HIPAA-Specific APIs

**GET** `/api/v1/compliance/hipaa/{account_id}/safeguards`

Returns HIPAA safeguard implementation percentages:
```json
{
  "technical": {
    "percentage": 85,
    "requirements": 20,
    "implemented": 17,
    "gaps": ["Encryption on all databases"]
  },
  "physical": {
    "percentage": 72,
    "requirements": 15,
    "implemented": 11
  },
  "administrative": {
    "percentage": 90,
    "requirements": 20,
    "implemented": 18
  },
  "overall": 82.3
}
```

**GET** `/api/v1/compliance/hipaa/{account_id}/controls-status`

Returns control status for donut chart:
```json
{
  "implemented": 33,
  "in_progress": 6,
  "not_started": 3,
  "percentage": {
    "implemented": 78.6,
    "in_progress": 14.3,
    "not_started": 7.1
  }
}
```

## Risk Rating System

### Severity Levels

| Level | Threshold | Color | Action |
|-------|-----------|-------|--------|
| CRITICAL | < 50% | Red | Immediate action required |
| HIGH | 50-70% | Orange | Urgent remediation needed |
| MEDIUM | 70-90% | Yellow | Plan remediation |
| LOW | >= 90% | Green | Maintain current state |

### CSV Export Format

All reports support CSV export with columns:
```
Control ID, Framework, Title, Status, Risk Level, Region, 
Last Checked, Evidence, Implementation Details, Due Date
```

## Database Schema

### Key Tables

#### compliance_controls
- `control_id`: Unique control identifier (e.g., "HIPAA-001")
- `framework`: Compliance framework
- `status`: Implementation status
- `risk_level`: Associated risk level
- `region`: Applicable region (for regulatory frameworks)
- `evidence`: Supporting documentation

#### compliance_assessments
- `assessment_id`: Unique assessment ID
- `account_id`: Cloud account ID
- `framework`: Framework assessed
- `score`: Compliance percentage (0-100)
- `risk_rating`: Overall risk rating
- `findings`: Identified gaps
- `recommendations`: Remediation plan

#### vulnerabilities
- `vuln_id`: Unique vulnerability ID
- `account_id`: Affected account
- `asset_type`: Resource type (EC2, RDS, etc.)
- `severity`: Risk level
- `vulnerability_type`: Category (misconfiguration, unencrypted, etc.)
- `compliance_impact`: Affected frameworks
- `status`: Remediation status

#### compliance_agent_tasks
- `task_id`: Task identifier
- `account_id`: Account performing check
- `query`: User query or check type
- `agent_type`: Which agent executed
- `status`: Task status (pending, running, completed, failed)
- `result`: JSON result data
- `execution_time_seconds`: How long it took

## Implementation Guide

### 1. Setup Database

Run migrations to create compliance tables:
```bash
alembic upgrade head
```

### 2. Install Dependencies

Add to `pyproject.toml`:
```toml
langchain = "^0.1.0"
langchain-anthropic = "^0.1.0"
langgraph = "^0.0.1"
```

### 3. Configure LLM

Set environment variables:
```bash
ANTHROPIC_API_KEY=sk-ant-...
```

### 4. Initialize Services

```python
from src.app.compliance.service import ComplianceService
from sqlmodel import Session

def compliance_service(session: Session) -> ComplianceService:
    return ComplianceService(session)
```

### 5. Register Routes

In main application:
```python
from src.app.compliance.routes import router as compliance_router

app.include_router(compliance_router)
```

## Advanced Features

### Custom Control Definitions

Add custom controls for your organization:
```python
control = ComplianceControl(
    control_id="CUSTOM-001",
    framework=ComplianceFramework.ISO27001,
    title="Custom Security Requirement",
    status=ControlStatus.IN_PROGRESS,
    risk_level=RiskLevel.HIGH
)
```

### Multi-Region Compliance

Track compliance by region for regulatory frameworks:
```python
request = ComplianceCheckRequestSchema(
    account_id="aws-prod",
    framework=ComplianceFramework.DPDPA,
    regions=["ap-south-1"]  # India region for DPDPA
)
```

### Compliance Reporting

Generate comprehensive reports:
```bash
GET /api/v1/compliance/report/compliance/{account_id}?format=csv
```

## Security Considerations

1. **Data Sensitivity**: Compliance data may contain sensitive findings
   - Implement role-based access control
   - Audit all access
   - Encrypt at rest and in transit

2. **AI Model Security**: Agentic AI processes sensitive data
   - Use approved LLM providers only
   - Implement prompt injection protections
   - Log all agent interactions

3. **Credential Management**: Never log or store credentials
   - Use IAM roles for cloud access
   - Rotate API keys regularly
   - Use parameter store for secrets

## Performance Optimization

### Caching

- Cache compliance assessments for 24 hours
- Cache vulnerability scans for 12 hours
- Cache regulatory requirements for 7 days

### Async Processing

- Run vulnerability scans asynchronously
- Use job queues for large account collections
- Return task IDs for long-running assessments

## Monitoring and Alerting

### Key Metrics

- Assessment completion time
- Number of controls evaluated
- Vulnerability discovery rate
- False positive rate
- Agent execution time

### Alerts

- Critical vulnerabilities discovered
- Compliance score drops below threshold
- Assessment failures
- Agent timeout

## Roadmap

### Phase 1 (Current)
- [x] HIPAA, PCI-DSS, SOC2 assessments
- [x] Vulnerability scanning
- [x] Risk assessment matrix
- [x] Basic AI search

### Phase 2 (Q1 2025)
- [ ] Automated remediation workflows
- [ ] Custom control builder
- [ ] Multi-account dashboards
- [ ] Advanced reporting

### Phase 3 (Q2 2025)
- [ ] Machine learning for risk prediction
- [ ] Continuous compliance monitoring
- [ ] Integration with SOAR platforms
- [ ] Threat intelligence feeds

## Support and Troubleshooting

### Common Issues

**Issue**: Assessment timeout
- **Solution**: Reduce account scope or use smaller regions

**Issue**: False positive vulnerabilities
- **Solution**: Whitelist specific resources or configurations

**Issue**: LLM API rate limits
- **Solution**: Implement request batching and retry logic

### Getting Help

- Check logs: `docker logs compliance-service`
- Review documentation: COMPLIANCE_MODULE.md
- Contact security team for framework-specific questions

## References

- [HIPAA Security Standards](https://www.hhs.gov/hipaa/for-professionals/security/index.html)
- [PCI DSS Standard](https://www.pcisecuritystandards.org/)
- [SOC 2 Trust Services Criteria](https://www.aicpa.org/soc)
- [ISO 27001](https://www.iso.org/isoiec-27001-information-security-management.html)
- [GDPR](https://gdpr-info.eu/)
- [EU AI Act](https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai)
- [ISO/IEC 42001](https://www.iso.org/standard/81230.html)
