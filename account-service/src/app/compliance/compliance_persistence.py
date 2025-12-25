"""
Compliance Persistence Service
Saves compliance assessment results from LLM agents to database
"""

import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.compliance.models import (
    ComplianceAssessment,
    ComplianceFramework,
    RiskLevel,
    Vulnerability,
    ComplianceAgentTask
)
from app.core.logging import get_logger

logger = get_logger(__name__)


class CompliancePersistenceService:
    """
    Saves compliance check results to database

    Integrates with the new agents_impl.py and compliance_triggers.py
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_compliance_assessment(
        self,
        account_id: str,
        framework: ComplianceFramework,
        framework_result: Dict[str, Any],
        resource_count: int
    ) -> ComplianceAssessment:
        """
        Save compliance assessment results to database

        Args:
            account_id: Account ID
            framework: Compliance framework (HIPAA, SOC2, etc.)
            framework_result: Results from agent analysis
            resource_count: Number of resources checked

        Returns:
            ComplianceAssessment record
        """
        summary = framework_result.get("summary", {})

        # Extract summary data
        overall_score = summary.get("overall_score", 0.0)
        risk_rating = summary.get("risk_rating", "unknown")
        total_controls = summary.get("total_controls_checked", 0)
        compliant_controls = summary.get("compliant_controls", 0)
        non_compliant_controls = summary.get("non_compliant_controls", 0)
        critical_findings = summary.get("critical_findings", [])
        recommendations = summary.get("top_recommendations", [])

        # Map risk_rating string to RiskLevel enum
        risk_level_map = {
            "critical": RiskLevel.CRITICAL,
            "high": RiskLevel.HIGH,
            "medium": RiskLevel.MEDIUM,
            "low": RiskLevel.LOW
        }
        risk_level = risk_level_map.get(risk_rating.lower(), RiskLevel.MEDIUM)

        # Create assessment record
        assessment = ComplianceAssessment(
            assessment_id=f"{framework.value}-{account_id}-{uuid.uuid4().hex[:8]}",
            account_id=account_id,
            framework=framework,
            score=float(overall_score),
            risk_rating=risk_level,
            total_controls=total_controls,
            implemented_controls=compliant_controls,
            in_progress_controls=0,  # Not tracked by agent yet
            not_started_controls=0,  # Not tracked by agent yet
            failed_controls=non_compliant_controls,
            assessment_date=datetime.utcnow(),
            methodology="automated_llm",
            findings="\n".join(critical_findings) if critical_findings else None,
            recommendations="\n".join(recommendations) if recommendations else None,
            assessor="LLM Compliance Agent"
        )

        self.session.add(assessment)
        await self.session.commit()
        await self.session.refresh(assessment)

        logger.info(
            f"Saved compliance assessment: {framework.value} for account {account_id} "
            f"(score: {overall_score:.1f}%, risk: {risk_rating})"
        )

        return assessment

    async def save_vulnerabilities(
        self,
        account_id: str,
        vulnerabilities: List[Dict[str, Any]]
    ) -> List[Vulnerability]:
        """
        Save vulnerabilities found by agents to database

        Args:
            account_id: Account ID
            vulnerabilities: List of vulnerabilities from agent scan

        Returns:
            List of Vulnerability records
        """
        saved_vulnerabilities = []

        for vuln_data in vulnerabilities:
            # Map severity string to RiskLevel enum
            severity_map = {
                "critical": RiskLevel.CRITICAL,
                "high": RiskLevel.HIGH,
                "medium": RiskLevel.MEDIUM,
                "low": RiskLevel.LOW
            }
            severity = severity_map.get(
                vuln_data.get("severity", "medium").lower(),
                RiskLevel.MEDIUM
            )

            # Create vulnerability record
            vulnerability = Vulnerability(
                vuln_id=f"VULN-{uuid.uuid4().hex[:12]}",
                account_id=account_id,
                asset_type=vuln_data.get("affected_resource", "unknown"),
                asset_id=vuln_data.get("affected_resource", "unknown"),
                asset_name=vuln_data.get("affected_resource", "unknown"),
                title=vuln_data.get("title", "Security Issue"),
                description=vuln_data.get("description", ""),
                vulnerability_type=vuln_data.get("vulnerability_type", "misconfiguration"),
                severity=severity,
                cvss_score=None,  # Not provided by agent yet
                discovered_date=datetime.utcnow(),
                last_seen=datetime.utcnow(),
                status="open",
                remediation_steps=vuln_data.get("remediation", ""),
                region="unknown",  # Could be extracted from resource data
                compliance_impact=None  # Could map findings to frameworks
            )

            self.session.add(vulnerability)
            saved_vulnerabilities.append(vulnerability)

        await self.session.commit()

        logger.info(
            f"Saved {len(saved_vulnerabilities)} vulnerabilities for account {account_id}"
        )

        return saved_vulnerabilities

    async def save_agent_task(
        self,
        account_id: str,
        agent_type: str,
        query: str,
        framework: Optional[ComplianceFramework] = None,
        status: str = "pending"
    ) -> ComplianceAgentTask:
        """
        Create a task record for tracking agent execution

        Returns:
            ComplianceAgentTask record
        """
        task = ComplianceAgentTask(
            task_id=str(uuid.uuid4()),
            account_id=account_id,
            query=query,
            agent_type=agent_type,
            framework=framework,
            status=status,
            created_at=datetime.utcnow()
        )

        self.session.add(task)
        await self.session.commit()
        await self.session.refresh(task)

        return task

    async def update_agent_task(
        self,
        task_id: str,
        status: str,
        result: Optional[str] = None,
        error: Optional[str] = None,
        execution_time_seconds: Optional[float] = None
    ):
        """
        Update agent task with results
        """
        stmt = select(ComplianceAgentTask).where(ComplianceAgentTask.task_id == task_id)
        result_obj = await self.session.execute(stmt)
        task = result_obj.scalar_one_or_none()

        if task:
            task.status = status
            task.result = result
            task.error = error
            task.execution_time_seconds = execution_time_seconds
            task.completed_at = datetime.utcnow()

            await self.session.commit()

            logger.info(f"Updated agent task {task_id} - status: {status}")

    async def get_latest_assessment(
        self,
        account_id: str,
        framework: Optional[ComplianceFramework] = None
    ) -> Optional[ComplianceAssessment]:
        """
        Get most recent compliance assessment

        Args:
            account_id: Account ID
            framework: Optional framework filter

        Returns:
            Latest ComplianceAssessment or None
        """
        stmt = (
            select(ComplianceAssessment)
            .where(ComplianceAssessment.account_id == account_id)
        )

        if framework:
            stmt = stmt.where(ComplianceAssessment.framework == framework)

        stmt = stmt.order_by(ComplianceAssessment.assessment_date.desc())

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_all_assessments(
        self,
        account_id: str,
        limit: int = 10
    ) -> List[ComplianceAssessment]:
        """
        Get recent compliance assessments for account

        Returns:
            List of ComplianceAssessment records
        """
        stmt = (
            select(ComplianceAssessment)
            .where(ComplianceAssessment.account_id == account_id)
            .order_by(ComplianceAssessment.assessment_date.desc())
            .limit(limit)
        )

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_open_vulnerabilities(
        self,
        account_id: str,
        severity: Optional[RiskLevel] = None
    ) -> List[Vulnerability]:
        """
        Get open vulnerabilities for account

        Args:
            account_id: Account ID
            severity: Optional severity filter

        Returns:
            List of open Vulnerability records
        """
        stmt = (
            select(Vulnerability)
            .where(Vulnerability.account_id == account_id)
            .where(Vulnerability.status == "open")
        )

        if severity:
            stmt = stmt.where(Vulnerability.severity == severity)

        stmt = stmt.order_by(Vulnerability.severity.desc(), Vulnerability.discovered_date.desc())

        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_vulnerability_counts(
        self,
        account_id: str
    ) -> Dict[str, int]:
        """
        Get vulnerability counts by severity

        Returns:
            Dict with counts by severity level
        """
        from sqlalchemy import func

        stmt = (
            select(
                Vulnerability.severity,
                func.count(Vulnerability.id).label('count')
            )
            .where(Vulnerability.account_id == account_id)
            .where(Vulnerability.status == "open")
            .group_by(Vulnerability.severity)
        )

        result = await self.session.execute(stmt)
        rows = result.all()

        counts = {
            "critical": 0,
            "high": 0,
            "medium": 0,
            "low": 0
        }

        for row in rows:
            severity_str = row.severity.value if hasattr(row.severity, 'value') else str(row.severity)
            counts[severity_str] = row.count

        return counts
