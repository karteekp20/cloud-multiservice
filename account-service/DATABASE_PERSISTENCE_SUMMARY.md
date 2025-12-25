# Database Persistence for Compliance System

## Overview

The compliance system now **automatically saves all results to the database** in addition to caching them in Redis.

## What Changed

### Before
- ✅ LLM agents analyze resources
- ✅ Results cached in Redis (1 hour TTL)
- ❌ Results NOT saved to database

### After (NOW)
- ✅ LLM agents analyze resources
- ✅ Results cached in Redis (1 hour TTL)
- ✅ **Results automatically saved to PostgreSQL database**

## Database Tables Used

### 1. `compliance_assessments`
Stores overall compliance assessment results per framework.

**Schema:**
```sql
- assessment_id (unique ID)
- account_id (which cloud account)
- framework (HIPAA, SOC2, GDPR, etc.)
- score (0-100 compliance score)
- risk_rating (critical, high, medium, low)
- total_controls (number of controls checked)
- implemented_controls (compliant count)
- failed_controls (non-compliant count)
- findings (critical findings text)
- recommendations (remediation steps)
- assessment_date (when check was run)
- methodology (automated_llm)
```

### 2. `vulnerabilities`
Stores individual security vulnerabilities found.

**Schema:**
```sql
- vuln_id (unique ID)
- account_id (which cloud account)
- asset_type (EC2, S3, RDS, etc.)
- asset_id (resource ID)
- title (vulnerability title)
- description (detailed description)
- vulnerability_type (misconfiguration, iam_issue, etc.)
- severity (critical, high, medium, low)
- discovered_date (when found)
- status (open, in_progress, remediated, accepted_risk)
- remediation_steps (how to fix)
```

## Flow Diagram

```
User clicks "Run Compliance Check"
           ↓
POST /compliance/check/on-demand
           ↓
ComplianceOrchestrator.run_on_demand_check()
           ↓
┌──────────────────────────────────────┐
│  1. Check Redis cache (1hr TTL)     │
│     - If cached: return instantly    │
│     - If not: continue...            │
└──────────────────────────────────────┘
           ↓
┌──────────────────────────────────────┐
│  2. Run LLM Analysis                 │
│     - HIPAAComplianceAgent           │
│     - SOC2ComplianceAgent            │
│     - GDPRComplianceAgent            │
│     - Analyze resources with LLM     │
└──────────────────────────────────────┘
           ↓
┌──────────────────────────────────────┐
│  3. Save to Database (NEW!)          │
│     ✅ Save to compliance_assessments│
│     ✅ Save to vulnerabilities       │
└──────────────────────────────────────┘
           ↓
┌──────────────────────────────────────┐
│  4. Cache in Redis                   │
│     - TTL: 1 hour                    │
│     - Fast retrieval                 │
└──────────────────────────────────────┘
           ↓
Return results to user
```

## New Files Created

### 1. `/src/app/compliance/compliance_persistence.py`
**Purpose:** Database persistence layer for compliance results

**Key Classes:**
- `CompliancePersistenceService` - Handles all database operations

**Key Methods:**
- `save_compliance_assessment()` - Save assessment to DB
- `save_vulnerabilities()` - Save vulnerabilities to DB
- `get_latest_assessment()` - Retrieve latest assessment
- `get_all_assessments()` - Get assessment history
- `get_open_vulnerabilities()` - Get open vulnerabilities
- `get_vulnerability_counts()` - Get counts by severity

### 2. Updated Files

**`/src/app/compliance/compliance_triggers.py`:**
- Added `CompliancePersistenceService` integration
- Automatically saves results after LLM analysis
- Saves both assessments and vulnerabilities

**`/src/app/compliance/routes_enhanced.py`:**
- Added 3 new database query endpoints:
  - `GET /assessments/{account_id}` - Get assessment history
  - `GET /vulnerabilities/{account_id}` - Get vulnerabilities
  - `GET /dashboard/{account_id}` - Get dashboard data

## New API Endpoints

### 1. Get Assessment History
```bash
GET /api/v1/compliance/assessments/{account_id}
```

**Query Parameters:**
- `framework` (optional) - Filter by HIPAA, SOC2, etc.
- `limit` (optional) - Limit results (default: 10)

**Response:**
```json
{
  "status": "success",
  "data": [
    {
      "assessment_id": "hipaa-123-abc12345",
      "account_id": "123",
      "framework": "hipaa",
      "score": 87.5,
      "risk_rating": "medium",
      "total_controls": 53,
      "implemented_controls": 45,
      "failed_controls": 8,
      "findings": "Encryption not enabled on 3 S3 buckets...",
      "recommendations": "Enable encryption on all S3 buckets...",
      "assessment_date": "2025-01-15T10:30:00Z"
    }
  ],
  "count": 1
}
```

### 2. Get Vulnerabilities
```bash
GET /api/v1/compliance/vulnerabilities/{account_id}
```

**Query Parameters:**
- `severity` (optional) - Filter by critical, high, medium, low
- `status` (optional) - Filter by open, in_progress, remediated

**Response:**
```json
{
  "status": "success",
  "data": [
    {
      "vuln_id": "VULN-abc123def456",
      "account_id": "123",
      "asset_type": "s3_bucket",
      "asset_id": "my-bucket",
      "title": "S3 Bucket Encryption Disabled",
      "description": "Bucket does not have encryption enabled",
      "vulnerability_type": "misconfiguration",
      "severity": "high",
      "discovered_date": "2025-01-15T10:30:00Z",
      "status": "open",
      "remediation_steps": "Enable AES-256 encryption on the bucket"
    }
  ],
  "total_count": 1,
  "counts_by_severity": {
    "critical": 2,
    "high": 8,
    "medium": 10,
    "low": 3
  }
}
```

### 3. Get Dashboard Data
```bash
GET /api/v1/compliance/dashboard/{account_id}
```

**Response:**
```json
{
  "status": "success",
  "data": {
    "account_id": "123",
    "overall_compliance_score": 85.3,
    "frameworks": {
      "hipaa": {
        "framework": "hipaa",
        "score": 87.5,
        "risk_rating": "medium",
        "assessment_date": "2025-01-15T10:30:00Z",
        "total_controls": 53,
        "compliant_controls": 45,
        "non_compliant_controls": 8
      },
      "soc2": {
        "framework": "soc2",
        "score": 83.1,
        "risk_rating": "medium",
        "assessment_date": "2025-01-15T09:45:00Z",
        "total_controls": 67,
        "compliant_controls": 58,
        "non_compliant_controls": 9
      }
    },
    "vulnerability_summary": {
      "total_open": 23,
      "by_severity": {
        "critical": 2,
        "high": 8,
        "medium": 10,
        "low": 3
      }
    },
    "last_assessment_date": "2025-01-15T10:30:00Z"
  }
}
```

## Benefits

### 1. **Historical Tracking**
- View compliance scores over time
- Track trends (improving vs degrading)
- Generate compliance history reports

### 2. **Audit Trail**
- Complete record of all compliance checks
- Proof for auditors and regulators
- Track who ran checks and when

### 3. **Compliance Dashboard**
- Show current compliance status from DB
- Display vulnerability trends
- No need to re-run expensive LLM checks

### 4. **Reporting**
- Generate compliance reports from historical data
- Export data for external tools
- Create compliance certifications

### 5. **Cost Optimization**
- Don't re-run LLM analysis for old data
- Query database instead of LLM
- Cache + DB = Best of both worlds

## Usage Examples

### Frontend Integration

**Display Compliance Dashboard:**
```typescript
// Fetch dashboard data from database
const response = await fetch('/api/v1/compliance/dashboard/123');
const data = await response.json();

// Display in UI
<ComplianceScore score={data.data.overall_compliance_score} />
<FrameworkResults frameworks={data.data.frameworks} />
<VulnerabilitySummary summary={data.data.vulnerability_summary} />
```

**Show Vulnerability List:**
```typescript
// Fetch open vulnerabilities
const response = await fetch('/api/v1/compliance/vulnerabilities/123?severity=critical');
const data = await response.json();

// Display in table
<VulnerabilityTable
  vulnerabilities={data.data}
  counts={data.counts_by_severity}
/>
```

**Compliance History Chart:**
```typescript
// Fetch assessment history
const response = await fetch('/api/v1/compliance/assessments/123?limit=30');
const data = await response.json();

// Plot compliance score over time
const scores = data.data.map(a => ({
  date: a.assessment_date,
  score: a.score,
  framework: a.framework
}));

<LineChart data={scores} />
```

## Performance

### Before (Cache Only)
- ❌ No historical data
- ❌ Re-run LLM for reports
- ❌ Lost data after cache expiry
- ⚠️ High LLM costs for repeated queries

### After (Cache + Database)
- ✅ Historical data preserved forever
- ✅ Query database for reports (no LLM cost)
- ✅ Audit trail for compliance
- ✅ Fast dashboard (cached) + historical (DB)

## Testing

### 1. Run Compliance Check
```bash
curl -X POST http://localhost:8000/api/v1/compliance/check/on-demand \
  -H "Content-Type: application/json" \
  -d '{
    "account_id": "1",
    "frameworks": ["hipaa"],
    "force_refresh": false
  }'
```

### 2. Verify Database Save
```bash
# Check assessment was saved
curl http://localhost:8000/api/v1/compliance/assessments/1?framework=hipaa

# Check vulnerabilities were saved
curl http://localhost:8000/api/v1/compliance/vulnerabilities/1
```

### 3. Check Dashboard
```bash
curl http://localhost:8000/api/v1/compliance/dashboard/1
```

## Summary

✅ **All compliance results are now automatically saved to the database**
✅ **3 new API endpoints to query stored data**
✅ **Historical tracking and audit trail**
✅ **No code changes needed in your workflow**
✅ **Works with both on-demand and automatic compliance modes**

The system now provides the best of both worlds:
- **Redis cache** for fast retrieval (1 hour)
- **Database storage** for historical data and reporting

Everything happens automatically - just run compliance checks as before, and the system handles the rest!
