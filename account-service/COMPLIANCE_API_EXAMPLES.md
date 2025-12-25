# Compliance Module - API Examples

## Quick Reference

All examples use `curl`. Replace `http://localhost:8000` with your actual endpoint.

---

## 1. Compliance Checks

### 1.1 Check HIPAA Compliance

```bash
curl -X POST http://localhost:8000/api/v1/compliance/check \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "framework": "hipaa",
    "query": "Check HIPAA compliance for our AWS production environment",
    "regions": ["us-east-1", "us-west-2"],
    "depth": "comprehensive"
  }'
```

**Response:**
```json
{
  "task_id": "task-550e8400-e29b-41d4-a716-446655440000",
  "account_id": "aws-prod-001",
  "framework": "hipaa",
  "status": "completed",
  "assessment": {
    "assessment_id": "assess-550e8400-e29b-41d4-a716-446655440001",
    "account_id": "aws-prod-001",
    "framework": "hipaa",
    "score": 78.5,
    "risk_rating": "medium",
    "total_controls": 42,
    "implemented_controls": 33,
    "in_progress_controls": 6,
    "not_started_controls": 3,
    "failed_controls": 0,
    "assessment_date": "2025-01-15T14:30:00Z",
    "findings": "PHI encryption not fully enabled on all RDS instances\nIAM policies lack principle of least privilege in 3 departments\nIncomplete audit logging for sensitive data access",
    "recommendations": "Enable encryption at rest for all RDS databases (Critical)\nAudit and revise IAM policies (High)\nImplement centralized logging with CloudTrail (High)\nUpdate disaster recovery plan to meet RTO (Medium)"
  }
}
```

### 1.2 Check PCI-DSS Compliance

```bash
curl -X POST http://localhost:8000/api/v1/compliance/check \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "framework": "pci_dss",
    "query": "Validate PCI-DSS compliance for payment processing systems"
  }'
```

**Response:**
```json
{
  "task_id": "task-550e8400-e29b-41d4-a716-446655440002",
  "account_id": "aws-prod-001",
  "framework": "pci_dss",
  "status": "completed",
  "assessment": {
    "assessment_id": "assess-550e8400-e29b-41d4-a716-446655440003",
    "score": 82.1,
    "risk_rating": "low",
    "total_controls": 12,
    "implemented_controls": 10,
    "in_progress_controls": 1,
    "not_started_controls": 1,
    "findings": "Payment data stored in unencrypted format in staging environment\nInsufficient network segmentation between payment systems",
    "recommendations": "Implement tokenization for card data\nDeploy network segmentation tools"
  }
}
```

### 1.3 Check SOC2 Compliance

```bash
curl -X POST http://localhost:8000/api/v1/compliance/check \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "framework": "soc2",
    "query": "Assess SOC2 compliance status",
    "depth": "comprehensive"
  }'
```

**Response:**
```json
{
  "task_id": "task-550e8400-e29b-41d4-a716-446655440004",
  "status": "completed",
  "assessment": {
    "score": 71.3,
    "risk_rating": "high",
    "total_controls": 25,
    "implemented_controls": 18,
    "in_progress_controls": 5,
    "not_started_controls": 2,
    "findings": "Monitoring and alerting not fully automated\nChange management procedures incomplete for cloud resources\nPrivacy assessment not documented for all data flows"
  }
}
```

### 1.4 Check GDPR Compliance (Europe)

```bash
curl -X POST http://localhost:8000/api/v1/compliance/check \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "framework": "gdpr",
    "query": "Check GDPR compliance for EU user data",
    "regions": ["eu-west-1", "eu-central-1"]
  }'
```

**Response:**
```json
{
  "task_id": "task-550e8400-e29b-41d4-a716-446655440005",
  "status": "completed",
  "assessment": {
    "score": 68.5,
    "risk_rating": "high",
    "findings": "Data residency not compliant with GDPR requirements\nConsent mechanism needs enhancement\nData retention policies incomplete"
  }
}
```

### 1.5 Check AI Compliance (ISO 42001)

```bash
curl -X POST http://localhost:8000/api/v1/compliance/check \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "framework": "iso42001",
    "query": "Assess AI Management System compliance"
  }'
```

**Response:**
```json
{
  "task_id": "task-550e8400-e29b-41d4-a716-446655440006",
  "status": "completed",
  "assessment": {
    "score": 55.0,
    "risk_rating": "high",
    "findings": "AI models lack transparency documentation\nBias testing not comprehensive\nInsufficient human-in-the-loop controls"
  }
}
```

---

## 2. Vulnerability Assessment

### 2.1 Full Vulnerability Scan

```bash
curl -X POST http://localhost:8000/api/v1/compliance/vulnerabilities/scan \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "asset_types": ["EC2", "RDS", "S3", "Lambda"],
    "regions": ["us-east-1"],
    "include_misconfigurations": true,
    "include_iam_issues": true,
    "include_encryption_checks": true
  }'
```

**Response:**
```json
{
  "task_id": "task-550e8400-e29b-41d4-a716-446655440007",
  "account_id": "aws-prod-001",
  "status": "completed",
  "vulnerabilities": [
    {
      "vuln_id": "MISC-0001",
      "account_id": "aws-prod-001",
      "asset_type": "S3",
      "asset_id": "bucket-1",
      "asset_name": "prod-config-bucket",
      "title": "S3 bucket allows public access",
      "description": "Bucket is publicly readable",
      "vulnerability_type": "misconfiguration",
      "severity": "critical",
      "discovered_date": "2025-01-15T10:00:00Z",
      "status": "open",
      "remediation_steps": "Block all public access to bucket",
      "compliance_impact": ["HIPAA", "PCI-DSS", "SOC2"]
    },
    {
      "vuln_id": "ENC-0002",
      "asset_type": "RDS",
      "asset_id": "db-prod-01",
      "asset_name": "production-postgres",
      "title": "RDS database lacks encryption at rest",
      "vulnerability_type": "encryption",
      "severity": "high",
      "discovered_date": "2025-01-14T15:30:00Z",
      "remediation_steps": "Enable encryption at rest for RDS instance",
      "compliance_impact": ["HIPAA", "PCI-DSS"]
    },
    {
      "vuln_id": "IAM-0003",
      "asset_type": "IAM",
      "asset_id": "role-dev-team",
      "asset_name": "DevTeam-Role",
      "title": "IAM role has overly permissive S3 access",
      "vulnerability_type": "iam_issue",
      "severity": "high",
      "discovered_date": "2025-01-13T09:15:00Z",
      "remediation_steps": "Restrict S3 permissions to specific buckets"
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

### 2.2 Scan Specific Assets

```bash
curl -X POST http://localhost:8000/api/v1/compliance/vulnerabilities/scan \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "asset_types": ["RDS"],
    "regions": ["us-east-1"],
    "include_encryption_checks": true
  }'
```

---

## 3. Vulnerability Queries

### 3.1 Get All Vulnerabilities

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/vulnerabilities/aws-prod-001" \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "vulnerabilities": [
    {
      "vuln_id": "MISC-0001",
      "asset_type": "S3",
      "severity": "critical"
    }
  ],
  "total": 27
}
```

### 3.2 Filter by Severity

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/vulnerabilities/aws-prod-001?severity=critical" \
  -H "Content-Type: application/json"
```

### 3.3 Get Trends (Remediation Burndown)

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/vulnerabilities/aws-prod-001/trends?days=30" \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "period_days": 30,
  "trends": [
    {
      "date": "2024-12-16T00:00:00Z",
      "open_vulnerabilities": 47,
      "patched_vulnerabilities": 0,
      "remediation_rate": 0.0
    },
    {
      "date": "2024-12-23T00:00:00Z",
      "open_vulnerabilities": 38,
      "patched_vulnerabilities": 9,
      "remediation_rate": 19.1
    },
    {
      "date": "2025-01-15T00:00:00Z",
      "open_vulnerabilities": 27,
      "patched_vulnerabilities": 20,
      "remediation_rate": 42.6
    }
  ]
}
```

### 3.4 Get Vulnerability Aging

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/vulnerabilities/aws-prod-001/aging" \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "age_brackets": [
    {
      "bracket": "0-30 days",
      "count": 8,
      "percentage": 29.6
    },
    {
      "bracket": "30-60 days",
      "count": 10,
      "percentage": 37.0
    },
    {
      "bracket": "60-90 days",
      "count": 5,
      "percentage": 18.5
    },
    {
      "bracket": "90-180 days",
      "count": 3,
      "percentage": 11.1
    },
    {
      "bracket": "180+ days",
      "count": 1,
      "percentage": 3.7
    }
  ]
}
```

---

## 4. AI-Powered Security Search

### 4.1 Search for Failing Controls

```bash
curl -X POST http://localhost:8000/api/v1/compliance/search \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "query": "Which HIPAA controls are currently failing in our AWS production environment?",
    "framework": "hipaa",
    "search_type": "compliance"
  }'
```

**Response:**
```json
{
  "task_id": "search-550e8400-e29b-41d4-a716-446655440008",
  "account_id": "aws-prod-001",
  "query": "Which HIPAA controls are currently failing?",
  "results": [
    {
      "type": "compliance_control",
      "id": "HIPAA-003",
      "title": "Technical Safeguards - Encryption",
      "status": "in_progress",
      "relevance": 0.95
    },
    {
      "type": "vulnerability",
      "id": "ENC-0002",
      "title": "RDS encryption not enabled",
      "severity": "high",
      "relevance": 0.90
    },
    {
      "type": "remediation",
      "title": "Enable encryption at rest for all RDS databases",
      "priority": "critical",
      "relevance": 0.88
    }
  ],
  "confidence_score": 87.5,
  "search_reasoning": "Found 3 critical issues blocking HIPAA compliance",
  "actionable_insights": [
    "Your AWS production environment has 3 critical misconfigurations affecting HIPAA compliance",
    "RDS encryption is the highest priority remediation to achieve HIPAA compliance",
    "IAM policies need immediate review for principle of least privilege"
  ]
}
```

### 4.2 Search for Unencrypted Resources

```bash
curl -X POST http://localhost:8000/api/v1/compliance/search \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "query": "Do we have any unencrypted databases in our India region that violate DPDPA?",
    "framework": "dpdpa",
    "search_type": "vulnerability"
  }'
```

### 4.3 Search for IAM Issues

```bash
curl -X POST http://localhost:8000/api/v1/compliance/search \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "query": "Show me all critical IAM permission issues in our production environment",
    "search_type": "general"
  }'
```

**Response:**
```json
{
  "task_id": "search-550e8400-e29b-41d4-a716-446655440009",
  "results": [
    {
      "type": "vulnerability",
      "id": "IAM-0003",
      "title": "Role has overly permissive S3 access",
      "severity": "high"
    },
    {
      "type": "remediation",
      "title": "Implement least privilege IAM policies",
      "priority": "high"
    }
  ],
  "confidence_score": 92.0,
  "actionable_insights": [
    "5 IAM roles have excessive permissions",
    "Immediate remediation required for dev-team role"
  ]
}
```

### 4.4 Generate SOC2 Readiness Report

```bash
curl -X POST http://localhost:8000/api/v1/compliance/search \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "aws-prod-001",
    "query": "Generate a SOC 2 readiness report for the last 30 days",
    "framework": "soc2"
  }'
```

---

## 5. Dashboards

### 5.1 Get Compliance Dashboard

```bash
curl -X GET http://localhost:8000/api/v1/compliance/dashboard/compliance/aws-prod-001 \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "frameworks": {
    "hipaa": {
      "assessment_id": "assess-123",
      "score": 78.5,
      "risk_rating": "medium"
    },
    "pci_dss": {
      "score": 82.1,
      "risk_rating": "low"
    },
    "soc2": {
      "score": 71.3,
      "risk_rating": "high"
    }
  },
  "hipaa_safeguards": {
    "assessment_id": "assess-123",
    "technical": {
      "implementation_percentage": 85.0,
      "gaps": ["Encryption on all databases"]
    },
    "physical": {
      "implementation_percentage": 72.0
    },
    "administrative": {
      "implementation_percentage": 90.0
    }
  },
  "risk_matrix": {
    "matrix": [
      [0, 0, 0, 1, 2],
      [0, 0, 1, 3, 2],
      [0, 1, 2, 5, 3],
      [1, 3, 5, 8, 4],
      [2, 2, 3, 4, 5]
    ]
  },
  "overall_compliance_score": 77.3,
  "critical_findings": [
    "S3 bucket publicly accessible",
    "RDS encryption not enabled",
    "Incomplete audit logging"
  ],
  "pending_controls": 12
}
```

### 5.2 Get Vulnerability Dashboard

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/dashboard/vulnerabilities/aws-prod-001?days=30" \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "severity_breakdown": [
    {
      "department": "Engineering",
      "critical": 2,
      "high": 3,
      "medium": 8,
      "low": 5,
      "total": 18
    },
    {
      "department": "DevOps",
      "critical": 0,
      "high": 2,
      "medium": 3,
      "low": 2,
      "total": 7
    },
    {
      "department": "Data",
      "critical": 0,
      "high": 0,
      "medium": 1,
      "low": 1,
      "total": 2
    }
  ],
  "remediation_trend": [
    {
      "date": "2024-12-16T00:00:00Z",
      "open_vulnerabilities": 47,
      "patched_vulnerabilities": 0
    },
    {
      "date": "2024-12-23T00:00:00Z",
      "open_vulnerabilities": 38,
      "patched_vulnerabilities": 9
    }
  ],
  "vulnerability_aging": [
    {
      "age_bracket": "0-30 days",
      "count": 8
    },
    {
      "age_bracket": "30-60 days",
      "count": 10
    }
  ],
  "total_vulnerabilities": 27,
  "critical_count": 2,
  "high_count": 5,
  "medium_count": 12,
  "low_count": 8,
  "average_remediation_time_days": 14.5,
  "oldest_vulnerability_age_days": 215
}
```

---

## 6. HIPAA-Specific Endpoints

### 6.1 Get HIPAA Safeguards

```bash
curl -X GET http://localhost:8000/api/v1/compliance/hipaa/aws-prod-001/safeguards \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "technical": {
    "percentage": 85.0,
    "requirements": 20,
    "implemented": 17,
    "gaps": ["Encryption on all databases", "TLS 1.2 minimum not enforced"]
  },
  "physical": {
    "percentage": 72.0,
    "requirements": 15,
    "implemented": 11,
    "gaps": ["Facility access logging"]
  },
  "administrative": {
    "percentage": 90.0,
    "requirements": 20,
    "implemented": 18
  },
  "overall": 82.3
}
```

### 6.2 Get HIPAA Controls Status

```bash
curl -X GET http://localhost:8000/api/v1/compliance/hipaa/aws-prod-001/controls-status \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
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

---

## 7. Risk Assessment

### 7.1 Get Risk Matrix

```bash
curl -X GET http://localhost:8000/api/v1/compliance/risk-matrix/aws-prod-001 \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "matrix": [
    [0, 0, 0, 1, 2],
    [0, 0, 1, 3, 2],
    [0, 1, 2, 5, 3],
    [1, 3, 5, 8, 4],
    [2, 2, 3, 4, 5]
  ],
  "description": "5x5 matrix where axes are Likelihood (horizontal) and Impact (vertical), values represent threat count in each cell"
}
```

---

## 8. Task Management

### 8.1 Get Task Status

```bash
curl -X GET http://localhost:8000/api/v1/compliance/task/task-550e8400-e29b-41d4-a716-446655440000 \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "task_id": "task-550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "created_at": "2025-01-15T14:20:00Z",
  "updated_at": "2025-01-15T14:30:00Z",
  "progress": 100,
  "execution_time_seconds": 10.5
}
```

### 8.2 Get Account Tasks

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/tasks/aws-prod-001?limit=10" \
  -H "Content-Type: application/json"
```

---

## 9. Reports and Exports

### 9.1 Export Compliance Report

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/report/compliance/aws-prod-001?format=csv" \
  -H "Content-Type: application/json" \
  -o compliance_report.csv
```

### 9.2 Export Vulnerability Report

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/report/vulnerability/aws-prod-001?format=csv" \
  -H "Content-Type: application/json" \
  -o vulnerability_report.csv
```

---

## 10. Regulatory Requirements

### 10.1 Get Requirements by Region

```bash
curl -X GET http://localhost:8000/api/v1/compliance/regulatory/requirements/aws-prod-001/eu-west-1 \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "region": "eu-west-1",
  "requirements": [
    {
      "framework": "gdpr",
      "requirement_text": "Personal data of EU citizens must be protected",
      "applicability": "always"
    },
    {
      "framework": "gdpr",
      "requirement_text": "Right to be forgotten must be implemented",
      "applicability": "always"
    }
  ]
}
```

### 10.2 Get Regulatory Report

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/regulatory/report/aws-prod-001?frameworks=gdpr,ccpa" \
  -H "Content-Type: application/json"
```

---

## 11. AI Compliance

### 11.1 Get AI Compliance Audit

```bash
curl -X GET http://localhost:8000/api/v1/compliance/ai-compliance/aws-prod-001 \
  -H "Content-Type: application/json"
```

**Response:**
```json
{
  "account_id": "aws-prod-001",
  "frameworks": ["iso42001", "eu_ai_act"],
  "models_in_use": ["claude-3-5-sonnet", "gpt-4"],
  "risk_classification": "High",
  "compliance_status": "in_progress",
  "audit_findings": [
    "Model documentation incomplete",
    "Bias testing not comprehensive"
  ]
}
```

---

## Error Responses

All errors follow standard HTTP status codes:

### 400 Bad Request

```json
{
  "detail": "Invalid framework specified"
}
```

### 404 Not Found

```json
{
  "detail": "Account not found"
}
```

### 500 Internal Server Error

```json
{
  "detail": "Compliance assessment failed. Please try again."
}
```

---

## Rate Limiting

- **Assessments**: 10 per minute per account
- **Scans**: 5 per minute per account
- **Searches**: 30 per minute per account

---

## Pagination

For list endpoints, use `limit` and `offset`:

```bash
curl -X GET "http://localhost:8000/api/v1/compliance/vulnerabilities/aws-prod-001?limit=20&offset=40"
```

---

## Filtering

Common filters:

```bash
# By severity
?severity=critical

# By status
?status=open

# By framework
?framework=hipaa

# By region
?region=us-east-1

# By department
?department=Engineering

# By date range
?start_date=2025-01-01&end_date=2025-01-15
```

---

## Examples Using Python Requests

```python
import requests
import json

BASE_URL = "http://localhost:8000/api/v1/compliance"

# Run HIPAA check
response = requests.post(
    f"{BASE_URL}/check",
    json={
        "account_id": "aws-prod-001",
        "framework": "hipaa",
        "query": "Check HIPAA compliance"
    }
)
print(json.dumps(response.json(), indent=2))

# Get compliance dashboard
response = requests.get(
    f"{BASE_URL}/dashboard/compliance/aws-prod-001"
)
print(json.dumps(response.json(), indent=2))

# Run vulnerability scan
response = requests.post(
    f"{BASE_URL}/vulnerabilities/scan",
    json={
        "account_id": "aws-prod-001",
        "asset_types": ["EC2", "RDS"]
    }
)
print(json.dumps(response.json(), indent=2))

# Search for security issues
response = requests.post(
    f"{BASE_URL}/search",
    json={
        "account_id": "aws-prod-001",
        "query": "Which HIPAA controls are failing?"
    }
)
print(json.dumps(response.json(), indent=2))
```

---

## Examples Using JavaScript/Node.js

```javascript
const BASE_URL = 'http://localhost:8000/api/v1/compliance';

// Run HIPAA check
async function runHIPAACheck() {
  const response = await fetch(`${BASE_URL}/check`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      account_id: 'aws-prod-001',
      framework: 'hipaa',
      query: 'Check HIPAA compliance'
    })
  });
  return response.json();
}

// Get compliance dashboard
async function getComplianceDashboard() {
  const response = await fetch(
    `${BASE_URL}/dashboard/compliance/aws-prod-001`
  );
  return response.json();
}

// Scan vulnerabilities
async function scanVulnerabilities() {
  const response = await fetch(`${BASE_URL}/vulnerabilities/scan`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      account_id: 'aws-prod-001',
      asset_types: ['EC2', 'RDS']
    })
  });
  return response.json();
}

// Search security issues
async function searchSecurityIssues() {
  const response = await fetch(`${BASE_URL}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      account_id: 'aws-prod-001',
      query: 'Which HIPAA controls are failing?'
    })
  });
  return response.json();
}

// Usage
(async () => {
  console.log(await runHIPAACheck());
})();
```

---

*Last Updated: January 15, 2025*
