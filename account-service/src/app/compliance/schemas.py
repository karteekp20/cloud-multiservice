"""
Compliance and Vulnerability Schemas for API validation
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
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
    ISO42001 = "iso42001"


class ControlStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    IMPLEMENTED = "implemented"
    FAILED = "failed"


class Safeguard(str, Enum):
    TECHNICAL = "technical"
    PHYSICAL = "physical"
    ADMINISTRATIVE = "administrative"


# ==================== COMPLIANCE REQUEST/RESPONSE SCHEMAS ====================

class ComplianceControlSchema(BaseModel):
    """Compliance Control"""
    control_id: str
    framework: ComplianceFramework
    title: str
    description: str
    requirement: str
    status: ControlStatus
    risk_level: RiskLevel
    region: str = "global"
    implementation_details: Optional[str] = None
    evidence: Optional[str] = None
    last_checked: Optional[datetime] = None
    due_date: Optional[datetime] = None
    owner: Optional[str] = None

    class Config:
        from_attributes = True


class ComplianceAssessmentSchema(BaseModel):
    """Compliance Assessment Response"""
    assessment_id: str
    account_id: str
    framework: ComplianceFramework
    score: float = Field(ge=0, le=100)
    risk_rating: RiskLevel
    total_controls: int
    implemented_controls: int
    in_progress_controls: int
    not_started_controls: int
    failed_controls: int
    assessment_date: datetime
    due_date: Optional[datetime] = None
    assessor: Optional[str] = None
    methodology: str = "automated"
    findings: Optional[str] = None
    recommendations: Optional[str] = None
    csv_data: Optional[str] = None

    class Config:
        from_attributes = True


class HIPAASafeguardMetricSchema(BaseModel):
    """HIPAA Safeguard Metric for Radar Chart"""
    assessment_id: str
    account_id: str
    safeguard_type: Safeguard
    implementation_percentage: float = Field(ge=0, le=100)
    total_requirements: int
    implemented_requirements: int
    gaps: Optional[List[str]] = None
    priority_areas: Optional[List[str]] = None

    class Config:
        from_attributes = True


class HIPAAComplianceSummarySchema(BaseModel):
    """HIPAA Compliance Summary for Dashboard"""
    assessment_id: str
    account_id: str
    overall_score: float
    technical_safeguard: HIPAASafeguardMetricSchema
    physical_safeguard: HIPAASafeguardMetricSchema
    administrative_safeguard: HIPAASafeguardMetricSchema
    compliance_status: ControlStatus
    controls_status_breakdown: Dict[str, int]  # {Implemented: X, In-Progress: Y, ...}
    critical_gaps: List[str]


# ==================== VULNERABILITY SCHEMAS ====================

class VulnerabilitySchema(BaseModel):
    """Vulnerability Details"""
    vuln_id: str
    account_id: str
    asset_type: str
    asset_id: str
    asset_name: str
    title: str
    description: str
    vulnerability_type: str
    severity: RiskLevel
    cvss_score: Optional[float] = None
    discovered_date: datetime
    last_seen: datetime
    remediation_date: Optional[datetime] = None
    status: str
    remediation_steps: Optional[str] = None
    department: Optional[str] = None
    region: str
    affected_users: Optional[int] = None
    compliance_impact: Optional[List[str]] = None
    root_cause: Optional[str] = None

    class Config:
        from_attributes = True


class VulnerabilityTrendSchema(BaseModel):
    """Vulnerability Trend Data"""
    account_id: str
    date: datetime
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    patched_count: int
    average_age_days: float

    class Config:
        from_attributes = True


class VulnerabilityStackedBarSchema(BaseModel):
    """For Stacked Bar Chart - Severity breakdown by Department"""
    department: str
    critical: int
    high: int
    medium: int
    low: int
    total: int


class VulnerabilityRemediationTrendSchema(BaseModel):
    """For Line Chart - Remediation burndown"""
    date: datetime
    open_vulnerabilities: int
    patched_vulnerabilities: int
    remediation_rate: float  # percentage


class VulnerabilityAgingSchema(BaseModel):
    """For Histogram - Vulnerability aging"""
    age_bracket: str  # "0-30 days", "30-60 days", etc.
    count: int
    percentage: float


class RiskAssessmentMatrixSchema(BaseModel):
    """5x5 Risk Assessment Matrix (Likelihood vs Impact)"""
    assessment_id: str
    account_id: str
    likelihood: int = Field(ge=1, le=5)
    impact: int = Field(ge=1, le=5)
    threat_type: str
    threat_count: int
    examples: Optional[List[str]] = None
    risk_level: RiskLevel  # Calculated from likelihood * impact


class RiskMatrixGridSchema(BaseModel):
    """Complete 5x5 Risk Matrix Grid"""
    assessment_id: str
    account_id: str
    matrix: Dict[str, Any]  # 5x5 grid with threat counts


# ==================== AGENTIC AI SCHEMAS ====================

class ComplianceCheckRequestSchema(BaseModel):
    """Request for compliance check via agentic AI"""
    account_id: str
    framework: Optional[ComplianceFramework] = None
    query: str  # e.g., "Check HIPAA compliance for our AWS production environment"
    regions: Optional[List[str]] = ["global"]
    depth: str = "comprehensive"  # quick, standard, comprehensive


class ComplianceCheckResponseSchema(BaseModel):
    """Response from compliance check agent"""
    task_id: str
    account_id: str
    framework: Optional[ComplianceFramework] = None
    status: str
    assessment: Optional[ComplianceAssessmentSchema] = None
    controls_evaluated: Optional[List[ComplianceControlSchema]] = None
    critical_findings: Optional[List[str]] = None
    recommendations: Optional[List[str]] = None
    execution_time_seconds: Optional[float] = None
    agent_reasoning: Optional[str] = None


class VulnerabilityAssessmentRequestSchema(BaseModel):
    """Request for vulnerability assessment via agentic AI"""
    account_id: str
    asset_types: Optional[List[str]] = None  # EC2, RDS, S3, Lambda, etc.
    regions: Optional[List[str]] = ["global"]
    include_misconfigurations: bool = True
    include_iam_issues: bool = True
    include_encryption_checks: bool = True


class VulnerabilityAssessmentResponseSchema(BaseModel):
    """Response from vulnerability assessment agent"""
    task_id: str
    account_id: str
    status: str
    vulnerabilities: Optional[List[VulnerabilitySchema]] = None
    summary: Optional[Dict[str, int]] = None  # critical, high, medium, low counts
    trends: Optional[VulnerabilityTrendSchema] = None
    recommendations: Optional[List[str]] = None


class SecurityAISearchRequestSchema(BaseModel):
    """Request for AI-powered security search"""
    account_id: str
    query: str
    context: Optional[str] = None
    framework: Optional[ComplianceFramework] = None
    search_type: str = "general"  # general, compliance, vulnerability, iam


class SecurityAISearchResponseSchema(BaseModel):
    """Response from AI security search"""
    task_id: str
    account_id: str
    query: str
    results: List[Dict[str, Any]]
    confidence_score: float = Field(ge=0, le=100)
    search_reasoning: str
    relevant_controls: Optional[List[str]] = None
    relevant_vulnerabilities: Optional[List[str]] = None
    actionable_insights: List[str]
    execution_time_seconds: Optional[float] = None


# ==================== DASHBOARD SCHEMAS ====================

class ComplianceDashboardSchema(BaseModel):
    """Compliance Dashboard Data"""
    account_id: str
    frameworks: Dict[str, ComplianceAssessmentSchema]
    hipaa_safeguards: Optional[HIPAAComplianceSummarySchema] = None
    risk_matrix: Optional[RiskMatrixGridSchema] = None
    recent_assessments: List[ComplianceAssessmentSchema]
    overall_compliance_score: float
    critical_findings: List[str]
    pending_controls: int


class VulnerabilityDashboardSchema(BaseModel):
    """Vulnerability Dashboard Data"""
    account_id: str
    severity_breakdown: List[VulnerabilityStackedBarSchema]
    remediation_trend: List[VulnerabilityRemediationTrendSchema]
    vulnerability_aging: List[VulnerabilityAgingSchema]
    total_vulnerabilities: int
    critical_count: int
    high_count: int
    medium_count: int
    low_count: int
    average_remediation_time_days: float
    oldest_vulnerability_age_days: int


class ComplianceReportSchema(BaseModel):
    """Comprehensive Compliance Report"""
    report_id: str
    account_id: str
    generated_date: datetime
    period_start: datetime
    period_end: datetime
    frameworks_assessed: List[ComplianceFramework]
    overall_score: float
    risk_rating: RiskLevel
    assessments: Dict[str, ComplianceAssessmentSchema]
    critical_findings: List[Dict[str, Any]]
    remediation_plan: List[Dict[str, Any]]
    csv_export: Optional[str] = None


class AIComplianceAuditSchema(BaseModel):
    """AI Compliance Audit (ISO 42001, EU AI Act)"""
    account_id: str
    framework: ComplianceFramework = ComplianceFramework.ISO42001
    ai_models_in_use: List[str]
    risk_classification: str
    transparency_level: str
    ethical_guidelines_implemented: bool
    bias_testing_conducted: bool
    audit_findings: List[str]
    compliance_status: ControlStatus
    next_audit_date: datetime
