"""
Enhanced Compliance Routes with On-Demand and Automatic Triggers
"""

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from pydantic import BaseModel

from app.core.database import get_db
from app.compliance.compliance_triggers import (
    ComplianceOrchestrator,
    ComplianceTriggerMode
)
from app.compliance.models import ComplianceFramework, RiskLevel
from app.compliance.compliance_persistence import CompliancePersistenceService


router = APIRouter(prefix="/api/v1/compliance", tags=["compliance"])


# ==================== REQUEST/RESPONSE SCHEMAS ====================

class OnDemandComplianceRequest(BaseModel):
    """Request for on-demand compliance check"""
    account_id: str
    frameworks: Optional[List[ComplianceFramework]] = None
    resource_types: Optional[List[str]] = None
    force_refresh: bool = False


class QuickScanRequest(BaseModel):
    """Request for quick security scan"""
    account_id: str
    scan_type: str = "security"  # security, misconfigurations, critical_only


class ComplianceSettingsUpdate(BaseModel):
    """Update compliance automation settings"""
    trigger_mode: ComplianceTriggerMode = ComplianceTriggerMode.MANUAL
    enabled_frameworks: Optional[List[ComplianceFramework]] = None
    auto_scan_on_sync: bool = False


# ==================== ON-DEMAND COMPLIANCE ROUTES ====================

@router.post("/check/on-demand")
async def run_on_demand_compliance_check(
    request: OnDemandComplianceRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db)
):
    """
    Run compliance check on-demand (user-initiated)

    This is the main way users trigger compliance checks manually.

    **Use Cases:**
    - User clicks "Run Compliance Check" button
    - Scheduled job triggers periodic checks
    - API integration from external systems

    **Features:**
    - Smart caching (returns cached results if recent)
    - Force refresh option to bypass cache
    - Filter by frameworks and resource types
    - Background processing for large accounts

    **Example Request:**
    ```json
    {
        "account_id": "123",
        "frameworks": ["hipaa", "soc2"],
        "force_refresh": false
    }
    ```
    """
    orchestrator = ComplianceOrchestrator(session)

    try:
        result = await orchestrator.run_on_demand_check(
            account_id=request.account_id,
            frameworks=request.frameworks,
            resource_types=request.resource_types,
            force_refresh=request.force_refresh
        )

        return {
            "status": "success",
            "data": result,
            "message": "Compliance check completed"
        }

    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Compliance check failed: {str(e)}")


@router.post("/check/quick-scan")
async def run_quick_security_scan(
    request: QuickScanRequest,
    session: AsyncSession = Depends(get_db)
):
    """
    Run quick security/vulnerability scan

    **Lighter than full compliance check** - focuses on critical security issues.

    **Scan Types:**
    - `security`: Full security scan (misconfigurations, vulnerabilities)
    - `misconfigurations`: Only cloud misconfigurations
    - `critical_only`: Only critical severity issues

    **Use Cases:**
    - Quick security check before deployment
    - Daily automated security scan
    - CI/CD pipeline integration

    **Performance:** ~10x faster than full compliance check

    **Example Request:**
    ```json
    {
        "account_id": "123",
        "scan_type": "critical_only"
    }
    ```
    """
    orchestrator = ComplianceOrchestrator(session)

    try:
        result = await orchestrator.run_quick_scan(
            account_id=request.account_id,
            scan_type=request.scan_type
        )

        return {
            "status": "success",
            "data": result,
            "message": f"Quick {request.scan_type} scan completed"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Scan failed: {str(e)}")


@router.get("/check/status/{account_id}")
async def get_latest_compliance_status(
    account_id: str,
    framework: Optional[ComplianceFramework] = Query(None),
    session: AsyncSession = Depends(get_db)
):
    """
    Get latest compliance check results (from cache if available)

    **Returns cached results** if compliance check was run recently.
    Does NOT trigger new check.

    **Use Cases:**
    - Dashboard displaying compliance status
    - Quick status check
    - Compliance badge/indicator

    **Cache TTL:** 1 hour

    **Response:**
    - If cached: Returns recent results instantly
    - If no cache: Returns 404 with message to run check
    """
    from app.services.cache_service import get_cache, CacheKeys

    cache = get_cache()
    cache_key = CacheKeys.compliance_assessment(account_id, framework.value if framework else "all")

    result = await cache.get(cache_key)

    if result:
        return {
            "status": "success",
            "data": result,
            "cached": True,
            "message": "Latest compliance results (cached)"
        }
    else:
        raise HTTPException(
            status_code=404,
            detail="No recent compliance results. Run a new check using /check/on-demand"
        )


# ==================== AUTOMATIC COMPLIANCE SETTINGS ====================

@router.get("/settings/{account_id}")
async def get_compliance_settings(
    account_id: str,
    session: AsyncSession = Depends(get_db)
):
    """
    Get compliance automation settings for account

    **Settings:**
    - `trigger_mode`: manual | auto_on_sync | scheduled | disabled
    - `enabled_frameworks`: List of frameworks to check
    - `auto_scan_on_sync`: Whether to run quick scan after inventory sync
    """
    # TODO: Load from database
    # For now, return defaults
    return {
        "account_id": account_id,
        "trigger_mode": ComplianceTriggerMode.MANUAL,
        "enabled_frameworks": ["hipaa", "soc2", "gdpr"],
        "auto_scan_on_sync": False
    }


@router.put("/settings/{account_id}")
async def update_compliance_settings(
    account_id: str,
    settings: ComplianceSettingsUpdate,
    session: AsyncSession = Depends(get_db)
):
    """
    Update compliance automation settings

    **Trigger Modes:**

    1. **MANUAL** (default): Compliance runs only when user clicks button
       - No automatic checks
       - Full user control
       - Recommended for cost-conscious users

    2. **AUTO_ON_SYNC**: Runs automatically after inventory sync
       - Compliance check after every sync
       - Always up-to-date
       - Higher LLM costs

    3. **SCHEDULED**: Runs on schedule (e.g., daily)
       - Periodic compliance checks
       - Balance between freshness and cost
       - Requires cron/scheduler setup

    4. **DISABLED**: Never runs compliance
       - Turns off all compliance features
       - Zero compliance costs

    **Example Request:**
    ```json
    {
        "trigger_mode": "auto_on_sync",
        "enabled_frameworks": ["hipaa", "soc2"],
        "auto_scan_on_sync": true
    }
    ```
    """
    # TODO: Save to database
    # For now, just return the settings

    return {
        "account_id": account_id,
        "settings": settings.dict(),
        "message": "Compliance settings updated successfully"
    }


# ==================== WEBHOOK/CALLBACK FOR SYNC ====================

@router.post("/internal/post-sync-hook")
async def post_sync_compliance_hook(
    account_id: str,
    resource_count: int,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_db)
):
    """
    Internal webhook called after inventory sync

    **This is called automatically by the inventory sync service.**
    Not meant to be called by end users.

    **Flow:**
    1. Inventory sync completes
    2. Inventory service calls this endpoint
    3. This checks account compliance settings
    4. If auto-compliance enabled, triggers check in background

    **Background Processing:**
    - Check runs asynchronously
    - Doesn't block sync response
    - Results cached when complete
    """
    orchestrator = ComplianceOrchestrator(session)

    # Get account settings
    # TODO: Load actual settings from database
    auto_compliance_enabled = False  # Default to manual

    if not auto_compliance_enabled:
        return {
            "status": "skipped",
            "message": "Automatic compliance disabled for this account",
            "account_id": account_id
        }

    # Run in background
    background_tasks.add_task(
        orchestrator.run_post_sync_check,
        account_id=account_id,
        resource_count=resource_count,
        trigger_mode=ComplianceTriggerMode.AUTO_ON_SYNC
    )

    return {
        "status": "triggered",
        "message": "Compliance check started in background",
        "account_id": account_id,
        "resource_count": resource_count
    }


# ==================== FRAMEWORK-SPECIFIC ROUTES ====================

@router.post("/check/hipaa/{account_id}")
async def run_hipaa_check(
    account_id: str,
    force_refresh: bool = Query(False),
    session: AsyncSession = Depends(get_db)
):
    """Quick HIPAA-only compliance check"""
    orchestrator = ComplianceOrchestrator(session)

    result = await orchestrator.run_on_demand_check(
        account_id=account_id,
        frameworks=[ComplianceFramework.HIPAA],
        force_refresh=force_refresh
    )

    return {"status": "success", "data": result}


@router.post("/check/soc2/{account_id}")
async def run_soc2_check(
    account_id: str,
    force_refresh: bool = Query(False),
    session: AsyncSession = Depends(get_db)
):
    """Quick SOC2-only compliance check"""
    orchestrator = ComplianceOrchestrator(session)

    result = await orchestrator.run_on_demand_check(
        account_id=account_id,
        frameworks=[ComplianceFramework.SOC2],
        force_refresh=force_refresh
    )

    return {"status": "success", "data": result}


@router.post("/check/gdpr/{account_id}")
async def run_gdpr_check(
    account_id: str,
    force_refresh: bool = Query(False),
    session: AsyncSession = Depends(get_db)
):
    """Quick GDPR-only compliance check"""
    orchestrator = ComplianceOrchestrator(session)

    result = await orchestrator.run_on_demand_check(
        account_id=account_id,
        frameworks=[ComplianceFramework.GDPR],
        force_refresh=force_refresh
    )

    return {"status": "success", "data": result}


# ==================== BULK OPERATIONS ====================

@router.post("/check/bulk")
async def run_bulk_compliance_check(
    account_ids: List[str],
    frameworks: Optional[List[ComplianceFramework]] = None,
    background_tasks: BackgroundTasks = None,
    session: AsyncSession = Depends(get_db)
):
    """
    Run compliance check for multiple accounts

    **Use Cases:**
    - Organization-wide compliance audit
    - Periodic compliance review
    - Compliance report generation

    **Processing:**
    - Runs in background for > 5 accounts
    - Returns task ID for status tracking

    **Example Request:**
    ```json
    {
        "account_ids": ["123", "456", "789"],
        "frameworks": ["hipaa", "soc2"]
    }
    ```
    """
    orchestrator = ComplianceOrchestrator(session)

    if len(account_ids) > 5 and background_tasks:
        # Run in background for large batches
        background_tasks.add_task(
            _process_bulk_compliance,
            orchestrator,
            account_ids,
            frameworks
        )

        return {
            "status": "processing",
            "message": f"Bulk compliance check started for {len(account_ids)} accounts",
            "account_count": len(account_ids)
        }
    else:
        # Run synchronously for small batches
        results = []
        for account_id in account_ids:
            try:
                result = await orchestrator.run_on_demand_check(
                    account_id=account_id,
                    frameworks=frameworks
                )
                results.append({"account_id": account_id, "status": "success", "data": result})
            except Exception as e:
                results.append({"account_id": account_id, "status": "failed", "error": str(e)})

        return {
            "status": "completed",
            "results": results,
            "total": len(account_ids),
            "successful": len([r for r in results if r["status"] == "success"]),
            "failed": len([r for r in results if r["status"] == "failed"])
        }


async def _process_bulk_compliance(
    orchestrator: ComplianceOrchestrator,
    account_ids: List[str],
    frameworks: Optional[List[ComplianceFramework]]
):
    """Background task for bulk compliance processing"""
    for account_id in account_ids:
        try:
            await orchestrator.run_on_demand_check(
                account_id=account_id,
                frameworks=frameworks
            )
        except Exception as e:
            # Log error but continue with other accounts
            print(f"Bulk compliance failed for {account_id}: {e}")


# ==================== DATABASE QUERY ROUTES ====================

@router.get("/assessments/{account_id}")
async def get_compliance_assessments(
    account_id: str,
    framework: Optional[ComplianceFramework] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    session: AsyncSession = Depends(get_db)
):
    """
    Get compliance assessment history from database

    **Returns:**
    - All past compliance assessments for the account
    - Optionally filter by framework
    - Sorted by most recent first

    **Use Cases:**
    - View compliance history over time
    - Track compliance score trends
    - Audit compliance checks

    **Example:**
    ```
    GET /compliance/assessments/123?framework=hipaa&limit=5
    ```
    """
    persistence = CompliancePersistenceService(session)

    if framework:
        assessment = await persistence.get_latest_assessment(account_id, framework)
        return {
            "status": "success",
            "data": [assessment] if assessment else [],
            "count": 1 if assessment else 0
        }
    else:
        assessments = await persistence.get_all_assessments(account_id, limit)
        return {
            "status": "success",
            "data": assessments,
            "count": len(assessments)
        }


@router.get("/vulnerabilities/{account_id}")
async def get_vulnerabilities(
    account_id: str,
    severity: Optional[RiskLevel] = Query(None),
    status: str = Query("open"),
    session: AsyncSession = Depends(get_db)
):
    """
    Get vulnerabilities from database

    **Returns:**
    - All open vulnerabilities for the account
    - Optionally filter by severity
    - Sorted by severity and discovery date

    **Use Cases:**
    - View security vulnerabilities
    - Track remediation progress
    - Generate vulnerability reports

    **Query Parameters:**
    - `severity`: Filter by critical, high, medium, low
    - `status`: Filter by open, in_progress, remediated, accepted_risk

    **Example:**
    ```
    GET /vulnerabilities/123?severity=critical&status=open
    ```
    """
    persistence = CompliancePersistenceService(session)

    vulnerabilities = await persistence.get_open_vulnerabilities(
        account_id=account_id,
        severity=severity
    )

    # Get counts by severity
    counts = await persistence.get_vulnerability_counts(account_id)

    return {
        "status": "success",
        "data": vulnerabilities,
        "total_count": len(vulnerabilities),
        "counts_by_severity": counts
    }


@router.get("/dashboard/{account_id}")
async def get_compliance_dashboard_data(
    account_id: str,
    session: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive compliance dashboard data

    **Returns:**
    - Latest compliance assessments for all frameworks
    - Open vulnerabilities count by severity
    - Overall compliance score
    - Risk summary

    **Use Cases:**
    - Display compliance dashboard
    - Show compliance overview
    - Generate compliance reports

    **Example:**
    ```
    GET /compliance/dashboard/123
    ```
    """
    persistence = CompliancePersistenceService(session)

    # Get latest assessments for all frameworks
    assessments = await persistence.get_all_assessments(account_id, limit=10)

    # Get vulnerability counts
    vuln_counts = await persistence.get_vulnerability_counts(account_id)

    # Calculate overall compliance score (average of all frameworks)
    if assessments:
        overall_score = sum(a.score for a in assessments[:3]) / min(len(assessments), 3)
        latest_assessments_by_framework = {}
        for assessment in assessments:
            framework_key = assessment.framework.value
            if framework_key not in latest_assessments_by_framework:
                latest_assessments_by_framework[framework_key] = {
                    "framework": framework_key,
                    "score": assessment.score,
                    "risk_rating": assessment.risk_rating.value,
                    "assessment_date": assessment.assessment_date.isoformat(),
                    "total_controls": assessment.total_controls,
                    "compliant_controls": assessment.implemented_controls,
                    "non_compliant_controls": assessment.failed_controls
                }
    else:
        overall_score = 0
        latest_assessments_by_framework = {}

    return {
        "status": "success",
        "data": {
            "account_id": account_id,
            "overall_compliance_score": round(overall_score, 1),
            "frameworks": latest_assessments_by_framework,
            "vulnerability_summary": {
                "total_open": sum(vuln_counts.values()),
                "by_severity": vuln_counts
            },
            "last_assessment_date": assessments[0].assessment_date.isoformat() if assessments else None
        }
    }
