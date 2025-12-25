# Compliance System Usage Guide

## Overview

The compliance system supports **two modes**:

1. **On-Demand** (Manual) - User triggers compliance check when needed
2. **Automatic** (Auto-on-Sync) - Runs automatically after inventory sync

Both modes are fully implemented and production-ready.

---

## 🎯 Mode Comparison

| Feature | On-Demand (Manual) | Automatic (Auto-on-Sync) |
|---------|-------------------|--------------------------|
| **Trigger** | User clicks button / API call | After every inventory sync |
| **Cost** | Low (only when needed) | Higher (runs frequently) |
| **Freshness** | Results may be stale | Always current |
| **Best For** | Cost-conscious users | Compliance-critical workloads |
| **Default** | ✅ Yes | ❌ No (opt-in) |

---

## 📖 Usage Examples

### 1. On-Demand Compliance Check (Recommended)

**Frontend Button Click:**
```typescript
// User clicks "Run Compliance Check" button
const runComplianceCheck = async (accountId: string) => {
  const response = await fetch('/api/v1/compliance/check/on-demand', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      account_id: accountId,
      frameworks: ['hipaa', 'soc2'],  // Optional: check specific frameworks
      force_refresh: false  // Use cache if available
    })
  });

  const result = await response.json();

  if (result.status === 'success') {
    console.log('Compliance Results:', result.data);
    // Show results to user
  }
};
```

**Backend API Call:**
```python
from app.compliance.compliance_triggers import ComplianceOrchestrator

orchestrator = ComplianceOrchestrator(session)

# Run compliance check
result = await orchestrator.run_on_demand_check(
    account_id="123",
    frameworks=[ComplianceFramework.HIPAA, ComplianceFramework.SOC2],
    force_refresh=False  # Skip cache for fresh results
)

print(f"Overall Score: {result['frameworks']['hipaa']['summary']['overall_score']}")
print(f"Critical Findings: {result['frameworks']['hipaa']['summary']['critical_findings']}")
```

---

### 2. Quick Security Scan (Faster)

**For quick checks before deployment:**
```python
orchestrator = ComplianceOrchestrator(session)

# Quick scan (10x faster than full compliance)
result = await orchestrator.run_quick_scan(
    account_id="123",
    scan_type="critical_only"  # Only critical issues
)

print(f"Critical vulnerabilities: {result['critical_count']}")
```

**Scan Types:**
- `security` - Full security scan
- `misconfigurations` - Only cloud misconfigurations
- `critical_only` - Only critical severity (fastest)

---

### 3. Automatic Compliance After Sync

**Integration in Resource Persistence Service:**

```python
# File: src/app/services/resource_persistence_service.py

from app.compliance.compliance_triggers import trigger_compliance_after_sync

class ResourcePersistenceService:

    async def save_discovered_resources(self, account_id: int, resources: dict):
        # ... existing sync code ...

        result = await self.bulk_upsert_resources(resources, account_id)

        # OPTION 1: Enable automatic compliance (runs every sync)
        await trigger_compliance_after_sync(
            session=self.session,
            account_id=str(account_id),
            resource_count=result['total'],
            auto_compliance_enabled=True  # Set to False to disable
        )

        return result
```

**When to Enable Auto-Compliance:**
- ✅ Healthcare/finance with strict compliance requirements
- ✅ Frequent resource changes need continuous monitoring
- ✅ Budget allows for higher LLM API costs

**When to Keep Manual:**
- ✅ Cost-conscious environments
- ✅ Infrequent resource changes
- ✅ Compliance checks on schedule (daily/weekly)

---

## 🔧 Configuration

### Per-Account Settings

**API Endpoint:**
```http
PUT /api/v1/compliance/settings/{account_id}
```

**Request Body:**
```json
{
  "trigger_mode": "manual",  // manual | auto_on_sync | scheduled | disabled
  "enabled_frameworks": ["hipaa", "soc2", "gdpr"],
  "auto_scan_on_sync": false  // Quick scan after sync (lighter than full check)
}
```

**Trigger Modes:**

1. **`manual`** (Default) ✅
   - Runs only when user clicks button
   - Lowest cost
   - Recommended for most users

2. **`auto_on_sync`**
   - Runs automatically after every inventory sync
   - Always up-to-date
   - Higher LLM costs (~$0.10-0.50 per check)

3. **`scheduled`**
   - Runs on cron schedule (daily, weekly)
   - Balance between freshness and cost
   - Requires scheduler setup

4. **`disabled`**
   - Never runs compliance
   - Zero compliance costs
   - For accounts that don't need compliance

---

## 🚀 API Endpoints

### On-Demand Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/compliance/check/on-demand` | POST | Full compliance check (all frameworks) |
| `/compliance/check/quick-scan` | POST | Quick security scan (faster) |
| `/compliance/check/hipaa/{account_id}` | POST | HIPAA-only check |
| `/compliance/check/soc2/{account_id}` | POST | SOC2-only check |
| `/compliance/check/gdpr/{account_id}` | POST | GDPR-only check |
| `/compliance/check/status/{account_id}` | GET | Get cached results (no new check) |

### Settings Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/compliance/settings/{account_id}` | GET | Get compliance settings |
| `/compliance/settings/{account_id}` | PUT | Update compliance settings |

### Database Query Endpoints (NEW)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/compliance/assessments/{account_id}` | GET | Get compliance assessment history from DB |
| `/compliance/vulnerabilities/{account_id}` | GET | Get vulnerabilities from DB |
| `/compliance/dashboard/{account_id}` | GET | Get comprehensive dashboard data from DB |

### Bulk Operations

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/compliance/check/bulk` | POST | Check multiple accounts |

---

## 💾 Database Persistence

**All compliance results are automatically saved to the database!**

When you run a compliance check (on-demand or automatic), the system:

1. **Runs LLM analysis** - Agents analyze your resources
2. **Caches results** - Stored in Redis for 1 hour (fast retrieval)
3. **Saves to database** - Permanent storage in PostgreSQL

### What Gets Saved

**Compliance Assessments** (`compliance_assessments` table):
- Overall compliance score (0-100%)
- Risk rating (critical, high, medium, low)
- Control counts (compliant vs non-compliant)
- Critical findings and recommendations
- Framework type (HIPAA, SOC2, GDPR, etc.)
- Assessment timestamp

**Vulnerabilities** (`vulnerabilities` table):
- Vulnerability title and description
- Severity level (critical, high, medium, low)
- Affected resource details
- Remediation steps
- Discovery timestamp
- Status (open, in_progress, remediated)

### Querying Stored Data

**Get Assessment History:**
```bash
curl http://localhost:8000/api/v1/compliance/assessments/123

# Filter by framework
curl http://localhost:8000/api/v1/compliance/assessments/123?framework=hipaa

# Limit results
curl http://localhost:8000/api/v1/compliance/assessments/123?limit=5
```

**Get Vulnerabilities:**
```bash
curl http://localhost:8000/api/v1/compliance/vulnerabilities/123

# Filter by severity
curl http://localhost:8000/api/v1/compliance/vulnerabilities/123?severity=critical
```

**Get Dashboard Data:**
```bash
curl http://localhost:8000/api/v1/compliance/dashboard/123
```

Returns:
```json
{
  "status": "success",
  "data": {
    "account_id": "123",
    "overall_compliance_score": 85.3,
    "frameworks": {
      "hipaa": {
        "score": 87.5,
        "risk_rating": "medium",
        "assessment_date": "2025-01-15T10:30:00Z",
        "compliant_controls": 45,
        "non_compliant_controls": 8
      },
      "soc2": {
        "score": 83.1,
        "risk_rating": "medium"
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

### Data Retention

- **Assessments**: Kept indefinitely for audit trail
- **Vulnerabilities**: Kept until status changed to "remediated"
- **Old records**: Can be archived/deleted based on retention policy

### Benefits of Database Storage

1. **Historical Tracking** - View compliance trends over time
2. **Audit Trail** - Complete record of all assessments
3. **Reporting** - Generate compliance reports from historical data
4. **Trend Analysis** - Track improvement or degradation
5. **Compliance Proof** - Evidence for auditors

---

## 💰 Cost Considerations

### LLM API Costs

**Per Compliance Check** (estimate):
- Small account (100 resources): $0.05 - $0.10
- Medium account (1000 resources): $0.20 - $0.50
- Large account (10000 resources): $1.00 - $3.00

**Cost Factors:**
- Number of resources
- Number of frameworks checked
- Model tier (Fast < Balanced < Flagship)
- Cache hit rate

**Cost Optimization:**

1. **Use caching** (default 1 hour TTL)
   ```python
   # First check: Full cost
   result1 = await orchestrator.run_on_demand_check(account_id="123")

   # Second check within 1 hour: FREE (cached)
   result2 = await orchestrator.run_on_demand_check(account_id="123")
   ```

2. **Check specific frameworks only**
   ```python
   # Check only HIPAA instead of all frameworks
   result = await orchestrator.run_on_demand_check(
       account_id="123",
       frameworks=[ComplianceFramework.HIPAA]  # Saves ~70% cost
   )
   ```

3. **Use quick scans for frequent checks**
   ```python
   # Quick scan costs ~10% of full compliance check
   result = await orchestrator.run_quick_scan(
       account_id="123",
       scan_type="critical_only"
   )
   ```

4. **Choose cheaper model tier**
   ```python
   from app.compliance.agents_impl import HIPAAComplianceAgent
   from app.compliance.llm_provider import ModelTier

   # Use fast/cheap model
   agent = HIPAAComplianceAgent()
   agent.llm = get_llm_client(tier=ModelTier.FAST)  # 5x cheaper
   ```

---

## 📊 Caching Strategy

**Default Cache TTLs:**
- Full compliance assessment: **1 hour**
- Quick security scan: **30 minutes**
- Dashboard compliance data: **5 minutes**

**Cache Keys:**
```python
from app.services.cache_service import CacheKeys

# Cache is automatic, but you can clear it manually:
from app.services.cache_service import clear_account_cache

await clear_account_cache(account_id="123")
```

**When Cache is Cleared:**
- After inventory sync (if auto-compliance enabled)
- Manual cache clear via API
- After 1 hour (automatic expiration)

---

## 🎨 Frontend Integration Examples

### React Component

```typescript
import { useState } from 'react';
import { complianceApi } from '@/api/client';

function ComplianceCheckButton({ accountId }) {
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);

  const runCheck = async () => {
    setLoading(true);
    try {
      const response = await complianceApi.runOnDemandCheck({
        account_id: accountId,
        frameworks: ['hipaa', 'soc2'],
        force_refresh: false
      });

      setResults(response.data);

      // Show success notification
      toast.success('Compliance check completed!');
    } catch (error) {
      toast.error('Compliance check failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <button
        onClick={runCheck}
        disabled={loading}
        className="btn btn-primary"
      >
        {loading ? (
          <>
            <Spinner /> Running Compliance Check...
          </>
        ) : (
          'Run Compliance Check'
        )}
      </button>

      {results && (
        <ComplianceResults data={results} />
      )}
    </div>
  );
}
```

### Display Results

```typescript
function ComplianceResults({ data }) {
  return (
    <div className="compliance-results">
      {Object.entries(data.frameworks).map(([framework, result]) => (
        <div key={framework} className="framework-card">
          <h3>{framework.toUpperCase()}</h3>

          <div className="score">
            Overall Score: {result.summary.overall_score.toFixed(1)}%
          </div>

          <div className="stats">
            <span>Compliant: {result.summary.compliant_controls}</span>
            <span>Non-Compliant: {result.summary.non_compliant_controls}</span>
          </div>

          {result.summary.critical_findings.length > 0 && (
            <div className="critical-findings">
              <h4>Critical Issues:</h4>
              <ul>
                {result.summary.critical_findings.map((finding, i) => (
                  <li key={i}>{finding}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
```

---

## 🔄 Flow Diagrams

### Manual Mode (On-Demand)
```
User clicks button
      ↓
POST /compliance/check/on-demand
      ↓
Check cache (1hr TTL)
      ↓
Cache hit? → Return cached results (instant)
      ↓
Cache miss? → Run LLM analysis (30-60s)
      ↓
Store in cache
      ↓
Return results
```

### Automatic Mode (Auto-on-Sync)
```
Inventory sync completes
      ↓
POST /compliance/internal/post-sync-hook
      ↓
Check account settings
      ↓
Auto-compliance enabled?
      ↓
Yes → Run in background (async)
      ↓
Results cached
      ↓
User can view instantly later
```

---

## 📝 Best Practices

### 1. **Start with Manual Mode**
   - Test compliance checks manually first
   - Understand costs before enabling auto-mode
   - Review results quality

### 2. **Use Framework Filters**
   - Don't check all frameworks if you only need one
   - Saves 50-80% on costs

### 3. **Leverage Caching**
   - Don't force refresh unless absolutely necessary
   - 1 hour cache is usually sufficient

### 4. **Monitor Costs**
   - Track LLM API spend per account
   - Set budget alerts
   - Use cheaper models for non-critical checks

### 5. **Schedule Appropriately**
   - Daily checks for production
   - Weekly checks for development
   - On-demand for testing

---

## 🐛 Troubleshooting

### Issue: "No LLM API key found"
**Solution:** Set environment variable:
```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

### Issue: High costs
**Solutions:**
1. Use `ModelTier.FAST` instead of `BALANCED`
2. Check only needed frameworks
3. Increase cache TTL
4. Use quick scans instead of full checks

### Issue: Slow compliance checks
**Solutions:**
1. Reduce `max_concurrent` (default 5)
2. Filter to specific resource types
3. Use quick scan for large accounts

---

## 🎯 Summary

**For Most Users:** Use **Manual Mode** (on-demand)
- Click button when needed
- Low cost
- Full control

**For Compliance-Critical:** Use **Auto Mode** (auto-on-sync)
- Always up-to-date
- Automated compliance
- Higher cost but worth it

**Quick Checks:** Use **Quick Scan**
- 10x faster
- 10x cheaper
- Good for CI/CD pipelines

All modes are production-ready and can be mixed per account based on requirements!
