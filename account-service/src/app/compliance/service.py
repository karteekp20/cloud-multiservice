"""
Compliance Service - Orchestrates compliance checks and vulnerability assessments
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlmodel import Session, select

from .models import (
    ComplianceFramework, RiskLevel, ControlStatus,
    ComplianceControl, ComplianceAssessment, HIPAASafeguardMetric,
    Vulnerability, VulnerabilityTrend, RiskAssessmentCell,
    ComplianceAgentTask, AIComplianceConfig
)
from .schemas import (
    ComplianceCheckRequestSchema, ComplianceCheckResponseSchema,
    VulnerabilityAssessmentRequestSchema, VulnerabilityAssessmentResponseSchema,
    SecurityAISearchRequestSchema, SecurityAISearchResponseSchema,
    ComplianceDashboardSchema, VulnerabilityDashboardSchema
)
from .agentic_ai import (
    HIPAAComplianceAgent, PCIDSSComplianceAgent, SOC2ComplianceAgent,
    RegulatoryComplianceAgent, AIComplianceAgent,
    VulnerabilityAssessmentAgent, SecuritySearchAgent,
    ComplianceCheckState, VulnerabilityCheckState, SecuritySearchState
)


class ComplianceService:
    """Service for managing compliance assessments"""
    
    def __init__(self, db: Session):
        self.db = db
        self.hipaa_agent = HIPAAComplianceAgent("HIPAAAgent")
        self.pci_agent = PCIDSSComplianceAgent("PCIDSSAgent")
        self.soc2_agent = SOC2ComplianceAgent("SOC2Agent")
        self.regulatory_agent = RegulatoryComplianceAgent("RegulatoryAgent")
        self.ai_agent = AIComplianceAgent("AIComplianceAgent")
    
    async def run_compliance_check(
        self,
        request: ComplianceCheckRequestSchema
    ) -> ComplianceCheckResponseSchema:
        """Run compliance check via agentic AI"""
        
        task_id = str(uuid.uuid4())
        
        try:
            # Create task record
            task = ComplianceAgentTask(
                task_id=task_id,
                account_id=request.account_id,
                query=request.query,
                agent_type="compliance_check",
                framework=request.framework,
                status="running"
            )
            self.db.add(task)
            self.db.commit()
            
            # Execute compliance check based on framework
            if request.framework == ComplianceFramework.HIPAA:
                assessment = await self._check_hipaa_compliance(request)
            elif request.framework == ComplianceFramework.PCI_DSS:
                assessment = await self._check_pci_compliance(request)
            elif request.framework == ComplianceFramework.SOC2:
                assessment = await self._check_soc2_compliance(request)
            elif request.framework in [ComplianceFramework.GDPR, ComplianceFramework.CCPA, 
                                       ComplianceFramework.DPDPA, ComplianceFramework.LGPD]:
                assessment = await self._check_regulatory_compliance(request)
            elif request.framework == ComplianceFramework.ISO42001:
                assessment = await self._check_ai_compliance(request)
            else:
                assessment = await self._check_all_frameworks(request)
            
            # Update task status
            task.status = "completed"
            task.result = assessment.model_dump_json() if assessment else None
            task.completed_at = datetime.utcnow()
            self.db.commit()
            
            return ComplianceCheckResponseSchema(
                task_id=task_id,
                account_id=request.account_id,
                framework=request.framework,
                status="completed",
                assessment=assessment
            )
            
        except Exception as e:
            task = self.db.exec(
                select(ComplianceAgentTask).where(ComplianceAgentTask.task_id == task_id)
            ).first()
            if task:
                task.status = "failed"
                task.error = str(e)
                self.db.commit()
            
            return ComplianceCheckResponseSchema(
                task_id=task_id,
                account_id=request.account_id,
                framework=request.framework,
                status="failed"
            )
    
    async def _check_hipaa_compliance(
        self,
        request: ComplianceCheckRequestSchema
    ) -> Optional[Dict]:
        """Check HIPAA compliance"""
        state = ComplianceCheckState(
            account_id=request.account_id,
            framework="HIPAA",
            query=request.query,
            regions=request.regions or ["global"],
            depth=request.depth
        )
        
        # Run HIPAA assessment
        state = await self.hipaa_agent.assess(state)
        
        # Create assessment record
        assessment = ComplianceAssessment(
            assessment_id=str(uuid.uuid4()),
            account_id=request.account_id,
            framework=ComplianceFramework.HIPAA,
            score=state.assessment_score,
            risk_rating=RiskLevel(state.risk_rating),
            total_controls=len(state.evaluated_controls or []),
            implemented_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "implemented"),
            in_progress_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "in_progress"),
            not_started_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "not_started"),
            failed_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "failed"),
            findings="\n".join(state.findings or []),
            recommendations="\n".join(state.recommendations or [])
        )
        self.db.add(assessment)
        self.db.commit()
        
        # Store individual controls
        for control in state.evaluated_controls or []:
            db_control = ComplianceControl(
                control_id=control.get("control_id"),
                framework=ComplianceFramework.HIPAA,
                title=control.get("title", ""),
                description="",
                requirement="",
                status=ControlStatus(control.get("status", "not_started")),
                risk_level=RiskLevel(control.get("risk_level", "medium"))
            )
            self.db.add(db_control)
        
        self.db.commit()
        
        return assessment.model_dump()
    
    async def _check_pci_compliance(
        self,
        request: ComplianceCheckRequestSchema
    ) -> Optional[Dict]:
        """Check PCI DSS compliance"""
        state = ComplianceCheckState(
            account_id=request.account_id,
            framework="PCI_DSS",
            query=request.query
        )
        
        state = await self.pci_agent.assess(state)
        
        assessment = ComplianceAssessment(
            assessment_id=str(uuid.uuid4()),
            account_id=request.account_id,
            framework=ComplianceFramework.PCI_DSS,
            score=state.assessment_score,
            risk_rating=RiskLevel(state.risk_rating),
            total_controls=len(state.evaluated_controls or []),
            implemented_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "implemented"),
            in_progress_controls=0,
            not_started_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "not_started"),
            failed_controls=0,
            findings="\n".join(state.findings or []),
            recommendations="\n".join(state.recommendations or [])
        )
        self.db.add(assessment)
        self.db.commit()
        
        return assessment.model_dump()
    
    async def _check_soc2_compliance(
        self,
        request: ComplianceCheckRequestSchema
    ) -> Optional[Dict]:
        """Check SOC2 compliance"""
        state = ComplianceCheckState(
            account_id=request.account_id,
            framework="SOC2",
            query=request.query
        )
        
        state = await self.soc2_agent.assess(state)
        
        assessment = ComplianceAssessment(
            assessment_id=str(uuid.uuid4()),
            account_id=request.account_id,
            framework=ComplianceFramework.SOC2,
            score=state.assessment_score,
            risk_rating=RiskLevel(state.risk_rating),
            total_controls=len(state.evaluated_controls or []),
            implemented_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "implemented"),
            in_progress_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "in_progress"),
            not_started_controls=0,
            failed_controls=0,
            findings="\n".join(state.findings or []),
            recommendations="\n".join(state.recommendations or [])
        )
        self.db.add(assessment)
        self.db.commit()
        
        return assessment.model_dump()
    
    async def _check_regulatory_compliance(
        self,
        request: ComplianceCheckRequestSchema
    ) -> Optional[Dict]:
        """Check regulatory compliance (GDPR, CCPA, DPDPA, LGPD)"""
        state = ComplianceCheckState(
            account_id=request.account_id,
            framework=request.framework.value if request.framework else "gdpr",
            query=request.query,
            regions=request.regions or ["global"]
        )
        
        state = await self.regulatory_agent.assess(state, state.framework)
        
        assessment = ComplianceAssessment(
            assessment_id=str(uuid.uuid4()),
            account_id=request.account_id,
            framework=request.framework or ComplianceFramework.GDPR,
            score=state.assessment_score,
            risk_rating=RiskLevel(state.risk_rating),
            total_controls=len(state.evaluated_controls or []),
            implemented_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "implemented"),
            in_progress_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "in_progress"),
            not_started_controls=0,
            failed_controls=0,
            findings="\n".join(state.findings or []),
            recommendations="\n".join(state.recommendations or [])
        )
        self.db.add(assessment)
        self.db.commit()
        
        return assessment.model_dump()
    
    async def _check_ai_compliance(
        self,
        request: ComplianceCheckRequestSchema
    ) -> Optional[Dict]:
        """Check AI compliance (ISO 42001, EU AI Act)"""
        state = ComplianceCheckState(
            account_id=request.account_id,
            framework="ISO42001",
            query=request.query
        )
        
        state = await self.ai_agent.assess(state)
        
        assessment = ComplianceAssessment(
            assessment_id=str(uuid.uuid4()),
            account_id=request.account_id,
            framework=ComplianceFramework.ISO42001,
            score=state.assessment_score,
            risk_rating=RiskLevel(state.risk_rating),
            total_controls=len(state.evaluated_controls or []),
            implemented_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "implemented"),
            in_progress_controls=sum(1 for c in (state.evaluated_controls or []) if c.get("status") == "in_progress"),
            not_started_controls=0,
            failed_controls=0,
            findings="\n".join(state.findings or []),
            recommendations="\n".join(state.recommendations or [])
        )
        self.db.add(assessment)
        self.db.commit()
        
        return assessment.model_dump()
    
    async def _check_all_frameworks(
        self,
        request: ComplianceCheckRequestSchema
    ) -> Optional[Dict]:
        """Check all frameworks"""
        # Run all checks in parallel
        tasks = [
            self._check_hipaa_compliance(
                ComplianceCheckRequestSchema(
                    account_id=request.account_id,
                    framework=ComplianceFramework.HIPAA,
                    query=request.query
                )
            ),
            self._check_pci_compliance(
                ComplianceCheckRequestSchema(
                    account_id=request.account_id,
                    framework=ComplianceFramework.PCI_DSS,
                    query=request.query
                )
            ),
            self._check_soc2_compliance(
                ComplianceCheckRequestSchema(
                    account_id=request.account_id,
                    framework=ComplianceFramework.SOC2,
                    query=request.query
                )
            )
        ]
        
        results = await asyncio.gather(*tasks)
        
        return {
            "assessments": results,
            "overall_score": sum(r.get("score", 0) for r in results) / len(results) if results else 0
        }


class VulnerabilityService:
    """Service for managing vulnerability assessments"""
    
    def __init__(self, db: Session):
        self.db = db
        self.vuln_agent = VulnerabilityAssessmentAgent("VulnerabilityAgent")
    
    async def run_vulnerability_assessment(
        self,
        request: VulnerabilityAssessmentRequestSchema
    ) -> VulnerabilityAssessmentResponseSchema:
        """Run vulnerability assessment via agentic AI"""
        
        task_id = str(uuid.uuid4())
        
        try:
            # Create task record
            task = ComplianceAgentTask(
                task_id=task_id,
                account_id=request.account_id,
                query="Vulnerability Assessment",
                agent_type="vulnerability_scan",
                status="running"
            )
            self.db.add(task)
            self.db.commit()
            
            # Create state and run assessment
            state = VulnerabilityCheckState(
                account_id=request.account_id,
                asset_types=request.asset_types,
                regions=request.regions or ["global"]
            )
            
            state = await self.vuln_agent.assess(state)
            
            # Store vulnerabilities in database
            for vuln in state.vulnerabilities:
                db_vuln = Vulnerability(
                    vuln_id=vuln.get("vuln_id"),
                    account_id=request.account_id,
                    asset_type=vuln.get("asset_type"),
                    asset_id=vuln.get("asset_id"),
                    asset_name=vuln.get("asset_name", ""),
                    title=vuln.get("title"),
                    description="",
                    vulnerability_type=vuln.get("type"),
                    severity=RiskLevel(vuln.get("severity")),
                    discovered_date=datetime.utcnow(),
                    region=request.regions[0] if request.regions else "global",
                    status="open"
                )
                self.db.add(db_vuln)
            
            self.db.commit()
            
            # Update task status
            task.status = "completed"
            task.completed_at = datetime.utcnow()
            self.db.commit()
            
            return VulnerabilityAssessmentResponseSchema(
                task_id=task_id,
                account_id=request.account_id,
                status="completed",
                vulnerabilities=[],  # Would populate from state.vulnerabilities
                summary={
                    "critical": state.critical_count,
                    "high": state.high_count,
                    "medium": state.medium_count,
                    "low": state.low_count,
                    "total": state.total_vulnerabilities
                }
            )
            
        except Exception as e:
            task = self.db.exec(
                select(ComplianceAgentTask).where(ComplianceAgentTask.task_id == task_id)
            ).first()
            if task:
                task.status = "failed"
                task.error = str(e)
                self.db.commit()
            
            raise


class SecuritySearchService:
    """Service for AI-powered security search"""
    
    def __init__(self, db: Session):
        self.db = db
        self.search_agent = SecuritySearchAgent("SecuritySearchAgent")
    
    async def search(
        self,
        request: SecurityAISearchRequestSchema
    ) -> SecurityAISearchResponseSchema:
        """Execute security search via AI"""
        
        task_id = str(uuid.uuid4())
        
        try:
            # Create task record
            task = ComplianceAgentTask(
                task_id=task_id,
                account_id=request.account_id,
                query=request.query,
                agent_type="ai_search",
                status="running"
            )
            self.db.add(task)
            self.db.commit()
            
            # Create state and run search
            state = SecuritySearchState(
                account_id=request.account_id,
                query=request.query,
                framework=request.framework,
                search_type=request.search_type
            )
            
            state = await self.search_agent.search(state)
            
            # Update task
            task.status = "completed"
            task.completed_at = datetime.utcnow()
            self.db.commit()
            
            return SecurityAISearchResponseSchema(
                task_id=task_id,
                account_id=request.account_id,
                query=request.query,
                results=state.results or [],
                confidence_score=state.confidence_score,
                search_reasoning=state.search_analysis or "",
                actionable_insights=state.actionable_insights or []
            )
            
        except Exception as e:
            task = self.db.exec(
                select(ComplianceAgentTask).where(ComplianceAgentTask.task_id == task_id)
            ).first()
            if task:
                task.status = "failed"
                task.error = str(e)
                self.db.commit()
            
            raise


class DashboardService:
    """Service for generating dashboard data"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def get_compliance_dashboard(
        self,
        account_id: str
    ) -> ComplianceDashboardSchema:
        """Get compliance dashboard data"""
        
        # Fetch latest assessments for each framework
        assessments = {}
        for framework in ComplianceFramework:
            latest = self.db.exec(
                select(ComplianceAssessment)
                .where(ComplianceAssessment.account_id == account_id)
                .where(ComplianceAssessment.framework == framework)
                .order_by(ComplianceAssessment.created_at.desc())
                .limit(1)
            ).first()
            if latest:
                assessments[framework.value] = latest
        
        return ComplianceDashboardSchema(
            account_id=account_id,
            frameworks={},  # Would populate from assessments
            overall_compliance_score=sum(a.score for a in assessments.values()) / len(assessments) if assessments else 0,
            critical_findings=[],
            pending_controls=0
        )
    
    async def get_vulnerability_dashboard(
        self,
        account_id: str
    ) -> VulnerabilityDashboardSchema:
        """Get vulnerability dashboard data"""
        
        # Fetch vulnerabilities for account
        vulns = self.db.exec(
            select(Vulnerability)
            .where(Vulnerability.account_id == account_id)
            .where(Vulnerability.status == "open")
        ).all()
        
        critical_count = sum(1 for v in vulns if v.severity == RiskLevel.CRITICAL)
        high_count = sum(1 for v in vulns if v.severity == RiskLevel.HIGH)
        medium_count = sum(1 for v in vulns if v.severity == RiskLevel.MEDIUM)
        low_count = sum(1 for v in vulns if v.severity == RiskLevel.LOW)
        
        return VulnerabilityDashboardSchema(
            account_id=account_id,
            severity_breakdown=[],
            remediation_trend=[],
            vulnerability_aging=[],
            total_vulnerabilities=len(vulns),
            critical_count=critical_count,
            high_count=high_count,
            medium_count=medium_count,
            low_count=low_count,
            average_remediation_time_days=0,
            oldest_vulnerability_age_days=0
        )
