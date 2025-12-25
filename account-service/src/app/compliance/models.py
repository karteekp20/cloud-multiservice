"""
Compliance and Vulnerability Models
Stores compliance assessments, vulnerabilities, and audit data
"""

from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, Column, String, Integer, Float, Boolean, DateTime, JSON
from enum import Enum


class RiskLevel(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class ComplianceFramework(str, Enum):
    HIPAA = "hipaa"
    PCI_DSS = "pci_dss"
    SOC2 = "soc2"
    ISO27001 = "iso27001"
    GDPR = "gdpr"
    CCPA = "ccpa"
    DPDPA = "dpdpa"
    LGPD = "lgpd"
    ISO42001 = "iso42001"  # AI Management System


class ControlStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    IMPLEMENTED = "implemented"
    FAILED = "failed"


class ComplianceControl(SQLModel, table=True):
    """Represents a compliance control (HIPAA, PCI, SOC2, etc.)"""
    __tablename__ = "compliance_controls"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    control_id: str = Field(index=True, unique=True)
    framework: ComplianceFramework = Field(index=True)
    title: str
    description: str
    requirement: str
    status: ControlStatus = Field(default=ControlStatus.NOT_STARTED)
    risk_level: RiskLevel
    region: str = Field(default="global")  # For GDPR/DPDPA/etc
    implementation_details: Optional[str] = None
    evidence: Optional[str] = None
    last_checked: Optional[datetime] = Field(default=None)
    due_date: Optional[datetime] = None
    owner: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ComplianceAssessment(SQLModel, table=True):
    """Overall compliance assessment for an account/environment"""
    __tablename__ = "compliance_assessments"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    assessment_id: str = Field(index=True, unique=True)
    account_id: str = Field(index=True)
    framework: ComplianceFramework = Field(index=True)
    score: float = Field(ge=0, le=100)  # 0-100 compliance score
    risk_rating: RiskLevel
    total_controls: int
    implemented_controls: int
    in_progress_controls: int
    not_started_controls: int
    failed_controls: int
    assessment_date: datetime = Field(default_factory=datetime.utcnow)
    due_date: Optional[datetime] = None
    assessor: Optional[str] = None
    methodology: str = Field(default="automated")
    findings: Optional[str] = None
    recommendations: Optional[str] = None
    csv_data: Optional[str] = None  # CSV export of controls
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Safeguard(str, Enum):
    """HIPAA Safeguards"""
    TECHNICAL = "technical"
    PHYSICAL = "physical"
    ADMINISTRATIVE = "administrative"


class HIPAASafeguardMetric(SQLModel, table=True):
    """HIPAA-specific safeguard metrics"""
    __tablename__ = "hipaa_safeguard_metrics"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    assessment_id: str = Field(index=True)
    account_id: str = Field(index=True)
    safeguard_type: Safeguard
    implementation_percentage: float = Field(ge=0, le=100)
    total_requirements: int
    implemented_requirements: int
    gaps: Optional[str] = None
    priority_areas: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class Vulnerability(SQLModel, table=True):
    """Represents a security vulnerability"""
    __tablename__ = "vulnerabilities"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    vuln_id: str = Field(index=True, unique=True)
    account_id: str = Field(index=True)
    asset_type: str  # EC2, RDS, S3, Lambda, etc.
    asset_id: str
    asset_name: str
    title: str
    description: str
    vulnerability_type: str  # Misconfiguration, Unencrypted Data, IAM Issue, etc.
    severity: RiskLevel = Field(index=True)
    cvss_score: Optional[float] = None
    discovered_date: datetime
    last_seen: datetime = Field(default_factory=datetime.utcnow)
    remediation_date: Optional[datetime] = None
    status: str = Field(default="open")  # open, in_progress, remediated, accepted_risk
    remediation_steps: Optional[str] = None
    department: Optional[str] = None
    region: str = Field(index=True)
    affected_users: Optional[int] = None
    compliance_impact: Optional[str] = None  # Which frameworks are impacted
    root_cause: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class VulnerabilityTrend(SQLModel, table=True):
    """Track vulnerability trends over time"""
    __tablename__ = "vulnerability_trends"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    account_id: str = Field(index=True)
    date: datetime = Field(index=True)
    critical_count: int = Field(default=0)
    high_count: int = Field(default=0)
    medium_count: int = Field(default=0)
    low_count: int = Field(default=0)
    patched_count: int = Field(default=0)
    average_age_days: float = Field(default=0)


class RiskAssessmentCell(SQLModel, table=True):
    """5x5 Risk Assessment Matrix (Likelihood vs Impact)"""
    __tablename__ = "risk_assessment_cells"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    assessment_id: str = Field(index=True)
    account_id: str = Field(index=True)
    likelihood: int = Field(ge=1, le=5)  # 1-5
    impact: int = Field(ge=1, le=5)  # 1-5
    threat_type: str
    threat_count: int = Field(default=0)
    examples: Optional[str] = None  # JSON list of threat examples
    created_at: datetime = Field(default_factory=datetime.utcnow)


class ComplianceAgentTask(SQLModel, table=True):
    """Track agentic AI tasks for compliance"""
    __tablename__ = "compliance_agent_tasks"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: str = Field(index=True, unique=True)
    account_id: str = Field(index=True)
    query: str
    agent_type: str  # compliance_check, vulnerability_scan, ai_search, etc.
    status: str = Field(default="pending")  # pending, running, completed, failed
    framework: Optional[ComplianceFramework] = None
    result: Optional[str] = None
    error: Optional[str] = None
    agent_reasoning: Optional[str] = None  # Track agent's reasoning
    created_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    execution_time_seconds: Optional[float] = None


class RegulatoryRequirement(SQLModel, table=True):
    """Stores regulatory requirements by region"""
    __tablename__ = "regulatory_requirements"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    requirement_id: str = Field(index=True, unique=True)
    framework: ComplianceFramework
    region: str = Field(index=True)
    requirement_text: str
    applicability: str  # always, conditional
    condition: Optional[str] = None  # e.g., "if data residency = India"
    implementation_guide: str
    created_at: datetime = Field(default_factory=datetime.utcnow)


class AIComplianceConfig(SQLModel, table=True):
    """Configuration for AI compliance checks (ISO 42001, EU AI Act)"""
    __tablename__ = "ai_compliance_config"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    account_id: str = Field(index=True, unique=True)
    framework: ComplianceFramework = Field(default=ComplianceFramework.ISO42001)
    ai_models_in_use: str  # JSON list of AI models
    risk_classification: str  # Unacceptable, High, Limited, Minimal
    transparency_level: str  # High, Medium, Low
    ethical_guidelines_implemented: Boolean = False
    bias_testing_conducted: Boolean = False
    model_documentation: Optional[str] = None
    last_audit: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
