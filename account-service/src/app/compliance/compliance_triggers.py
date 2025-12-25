"""
Compliance Trigger System
Supports both automatic (on-sync) and on-demand compliance checking
"""

from typing import Optional, List
from enum import Enum
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models import CloudAccount
from app.compliance.models import ComplianceFramework, ComplianceAgentTask
from app.compliance.agents_impl import (
    HIPAAComplianceAgent,
    PCIDSSComplianceAgent,
    SOC2ComplianceAgent,
    GDPRComplianceAgent,
    VulnerabilityAssessmentAgent
)
from app.services.cache_service import get_cache, CacheKeys, CacheTTL
from app.compliance.compliance_persistence import CompliancePersistenceService
from app.core.logging import get_logger

logger = get_logger(__name__)


class ComplianceTriggerMode(str, Enum):
    """How compliance checks are triggered"""
    MANUAL = "manual"  # Only when user requests
    AUTO_ON_SYNC = "auto_on_sync"  # Automatically after inventory sync
    SCHEDULED = "scheduled"  # Periodic scheduled checks
    DISABLED = "disabled"  # Never run compliance checks


class ComplianceOrchestrator:
    """
    Orchestrates compliance checking with multiple trigger modes

    Usage:
        # On-demand compliance check
        orchestrator = ComplianceOrchestrator(session)
        result = await orchestrator.run_on_demand_check(
            account_id="123",
            frameworks=[ComplianceFramework.HIPAA]
        )

        # Automatic check after sync
        orchestrator = ComplianceOrchestrator(session)
        await orchestrator.run_post_sync_check(
            account_id="123",
            resource_count=1500
        )
    """

    def __init__(self, session: AsyncSession):
        self.session = session
        self.cache = get_cache()
        self.persistence = CompliancePersistenceService(session)

    async def run_on_demand_check(
        self,
        account_id: str,
        frameworks: Optional[List[ComplianceFramework]] = None,
        resource_types: Optional[List[str]] = None,
        force_refresh: bool = False
    ) -> dict:
        """
        Run compliance check on-demand (user-initiated)

        Args:
            account_id: Account to check
            frameworks: List of frameworks to check (default: all enabled)
            resource_types: Filter to specific resource types
            force_refresh: Skip cache and force new check

        Returns:
            dict with results for each framework
        """
        logger.info(f"On-demand compliance check requested for account {account_id}")

        # Check cache first (unless force_refresh)
        if not force_refresh:
            cached_results = await self._get_cached_results(account_id, frameworks)
            if cached_results:
                logger.info(f"Returning cached compliance results for {account_id}")
                return cached_results

        # Get account
        account = await self._get_account(account_id)
        if not account:
            raise ValueError(f"Account {account_id} not found")

        # Determine which frameworks to check
        frameworks_to_check = frameworks or await self._get_enabled_frameworks(account)

        # Get resources
        resources = await self._get_resources(account_id, resource_types)

        if not resources:
            logger.warning(f"No resources found for account {account_id}")
            return {
                "account_id": account_id,
                "status": "completed",
                "message": "No resources to check",
                "frameworks": {},
                "timestamp": datetime.utcnow().isoformat()
            }

        # Run checks for each framework
        results = {}
        for framework in frameworks_to_check:
            logger.info(f"Running {framework.value} compliance check...")

            framework_result = await self._check_framework(
                account_id=account_id,
                framework=framework,
                resources=resources
            )

            results[framework.value] = framework_result

            # Save to database
            try:
                await self.persistence.save_compliance_assessment(
                    account_id=account_id,
                    framework=framework,
                    framework_result=framework_result,
                    resource_count=len(resources)
                )
            except Exception as e:
                logger.error(f"Failed to save assessment to DB: {e}")

        # Cache results
        cache_key = CacheKeys.compliance_assessment(account_id, "all")
        await self.cache.set(cache_key, results, ttl=CacheTTL.COMPLIANCE_ASSESSMENT)

        return {
            "account_id": account_id,
            "status": "completed",
            "frameworks": results,
            "resource_count": len(resources),
            "timestamp": datetime.utcnow().isoformat()
        }

    async def run_post_sync_check(
        self,
        account_id: str,
        resource_count: int,
        trigger_mode: ComplianceTriggerMode = ComplianceTriggerMode.AUTO_ON_SYNC
    ) -> Optional[dict]:
        """
        Run compliance check automatically after inventory sync

        This can be called from the inventory sync service.

        Args:
            account_id: Account that was synced
            resource_count: Number of resources synced
            trigger_mode: How to trigger (AUTO_ON_SYNC or DISABLED)

        Returns:
            Compliance results if run, None if skipped
        """
        # Check if automatic compliance is enabled
        if trigger_mode == ComplianceTriggerMode.DISABLED:
            logger.info(f"Automatic compliance disabled for account {account_id}")
            return None

        if trigger_mode == ComplianceTriggerMode.MANUAL:
            logger.info(f"Compliance is manual-only for account {account_id}, skipping auto-check")
            return None

        logger.info(
            f"Running automatic compliance check after sync for account {account_id} "
            f"({resource_count} resources)"
        )

        # Run on-demand check (will use cache if available)
        return await self.run_on_demand_check(
            account_id=account_id,
            force_refresh=True  # Force new check after sync
        )

    async def run_quick_scan(
        self,
        account_id: str,
        scan_type: str = "security"
    ) -> dict:
        """
        Run quick vulnerability/security scan (lighter than full compliance)

        Args:
            account_id: Account to scan
            scan_type: "security", "misconfigurations", or "critical_only"

        Returns:
            Scan results
        """
        logger.info(f"Running quick {scan_type} scan for account {account_id}")

        resources = await self._get_resources(account_id)

        if not resources:
            return {
                "account_id": account_id,
                "scan_type": scan_type,
                "vulnerabilities": [],
                "status": "completed"
            }

        # Use vulnerability agent
        vuln_agent = VulnerabilityAssessmentAgent()

        vulnerabilities = await vuln_agent.scan_for_misconfigurations(resources)

        # Filter by scan type
        if scan_type == "critical_only":
            vulnerabilities = [v for v in vulnerabilities if v.get("severity") == "critical"]

        # Save vulnerabilities to database
        try:
            await self.persistence.save_vulnerabilities(
                account_id=account_id,
                vulnerabilities=vulnerabilities
            )
        except Exception as e:
            logger.error(f"Failed to save vulnerabilities to DB: {e}")

        return {
            "account_id": account_id,
            "scan_type": scan_type,
            "vulnerabilities": vulnerabilities,
            "total_count": len(vulnerabilities),
            "critical_count": len([v for v in vulnerabilities if v.get("severity") == "critical"]),
            "high_count": len([v for v in vulnerabilities if v.get("severity") == "high"]),
            "timestamp": datetime.utcnow().isoformat()
        }

    async def _check_framework(
        self,
        account_id: str,
        framework: ComplianceFramework,
        resources: List[dict]
    ) -> dict:
        """Run compliance check for specific framework"""

        # Create appropriate agent
        agent = self._create_agent(framework)

        # Get controls for this framework
        controls = await self._get_framework_controls(framework)

        # Run analysis
        analysis_results = await agent.batch_analyze_resources(
            resources=resources,
            controls=controls,
            max_concurrent=5
        )

        # Generate summary
        summary = await agent.generate_summary(analysis_results)

        return {
            "framework": framework.value,
            "summary": summary,
            "detailed_results": analysis_results,
            "llm_calls": agent.llm_calls
        }

    def _create_agent(self, framework: ComplianceFramework):
        """Create agent for framework"""
        agents = {
            ComplianceFramework.HIPAA: HIPAAComplianceAgent,
            ComplianceFramework.PCI_DSS: PCIDSSComplianceAgent,
            ComplianceFramework.SOC2: SOC2ComplianceAgent,
            ComplianceFramework.GDPR: GDPRComplianceAgent,
        }

        agent_class = agents.get(framework)
        if not agent_class:
            raise ValueError(f"No agent for framework {framework}")

        return agent_class()

    async def _get_account(self, account_id: str):
        """Get account from database"""
        from app.models import CloudAccount

        stmt = select(CloudAccount).where(CloudAccount.id == int(account_id))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def _get_resources(
        self,
        account_id: str,
        resource_types: Optional[List[str]] = None
    ) -> List[dict]:
        """Get resources for account"""
        from app.models import CloudResource

        stmt = (
            select(CloudResource)
            .where(CloudResource.account_id == int(account_id))
            .where(CloudResource.is_deleted == False)
        )

        if resource_types:
            stmt = stmt.where(CloudResource.resource_type.in_(resource_types))

        result = await self.session.execute(stmt)
        resources = result.scalars().all()

        # Convert to dict
        return [
            {
                "resource_id": r.resource_id,
                "resource_type": r.resource_type,
                "resource_name": r.resource_name,
                "resource_config": r.resource_config,
                "tags": r.tags,
                "region": r.region,
                "state": r.state
            }
            for r in resources
        ]

    async def _get_enabled_frameworks(self, account) -> List[ComplianceFramework]:
        """Get enabled compliance frameworks for account"""
        # TODO: Add account-level framework preferences
        # For now, return common frameworks
        return [
            ComplianceFramework.HIPAA,
            ComplianceFramework.SOC2,
            ComplianceFramework.GDPR
        ]

    async def _get_framework_controls(self, framework: ComplianceFramework) -> List[dict]:
        """Get compliance controls for framework"""
        # TODO: Load from database or config file
        # For now, return sample controls

        controls_map = {
            ComplianceFramework.HIPAA: [
                {
                    "control_id": "HIPAA-164.312(a)(2)(iv)",
                    "title": "Encryption at Rest",
                    "requirement": "Implement mechanism to encrypt electronic PHI at rest"
                },
                {
                    "control_id": "HIPAA-164.312(e)(1)",
                    "title": "Encryption in Transit",
                    "requirement": "Implement mechanism to encrypt electronic PHI in transit"
                },
                {
                    "control_id": "HIPAA-164.308(a)(1)(ii)(D)",
                    "title": "Information System Activity Review",
                    "requirement": "Implement procedures to regularly review records of information system activity"
                }
            ],
            ComplianceFramework.SOC2: [
                {
                    "control_id": "SOC2-CC6.1",
                    "title": "Logical and Physical Access Controls",
                    "requirement": "Implement logical and physical access controls"
                },
                {
                    "control_id": "SOC2-CC6.6",
                    "title": "Encryption",
                    "requirement": "Transmit and store confidential information securely"
                }
            ],
            ComplianceFramework.GDPR: [
                {
                    "control_id": "GDPR-Art32",
                    "title": "Security of Processing",
                    "requirement": "Implement appropriate technical and organizational measures"
                }
            ]
        }

        return controls_map.get(framework, [])

    async def _get_cached_results(
        self,
        account_id: str,
        frameworks: Optional[List[ComplianceFramework]]
    ) -> Optional[dict]:
        """Get cached compliance results if available"""
        cache_key = CacheKeys.compliance_assessment(account_id, "all")
        return await self.cache.get(cache_key)


# ========================================
# INTEGRATION WITH INVENTORY SYNC
# ========================================

async def trigger_compliance_after_sync(
    session: AsyncSession,
    account_id: str,
    resource_count: int,
    auto_compliance_enabled: bool = True
):
    """
    Call this from inventory sync service to trigger compliance check

    Args:
        session: Database session
        account_id: Account that was synced
        resource_count: Number of resources synced
        auto_compliance_enabled: Whether to run automatic compliance

    Example integration in resource_persistence_service.py:

        # After saving resources
        result = await self.save_discovered_resources(...)

        # Trigger compliance check
        from app.compliance.compliance_triggers import trigger_compliance_after_sync

        await trigger_compliance_after_sync(
            session=self.session,
            account_id=account_id,
            resource_count=result['total_saved'],
            auto_compliance_enabled=True
        )
    """
    if not auto_compliance_enabled:
        logger.info(f"Automatic compliance disabled for account {account_id}")
        return None

    orchestrator = ComplianceOrchestrator(session)

    # Determine trigger mode (could come from account settings)
    trigger_mode = ComplianceTriggerMode.AUTO_ON_SYNC

    return await orchestrator.run_post_sync_check(
        account_id=account_id,
        resource_count=resource_count,
        trigger_mode=trigger_mode
    )
