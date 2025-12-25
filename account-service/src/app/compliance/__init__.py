"""
Compliance and Vulnerability Management Module

This module provides:
1. Compliance assessments (HIPAA, PCI-DSS, SOC2, ISO27001, GDPR, CCPA, DPDPA, LGPD, ISO42001)
2. Vulnerability assessments and scanning
3. Risk assessment matrices
4. AI-powered security search
5. Dashboard visualizations
6. Agentic AI for automated compliance checking

Key Components:
- models: Database models for compliance and vulnerability data
- schemas: Pydantic schemas for API validation
- agentic_ai: Multi-agent AI framework for compliance automation
- service: Business logic for compliance and vulnerability management
- routes: FastAPI routes for compliance APIs

Example Usage:
```python
from src.app.compliance.service import ComplianceService
from src.app.compliance.schemas import ComplianceCheckRequestSchema

service = ComplianceService(session)
request = ComplianceCheckRequestSchema(
    account_id="12345",
    framework="hipaa",
    query="Check HIPAA compliance for our AWS environment"
)
response = await service.run_compliance_check(request)
```
"""

from .models import (
    RiskLevel,
    ComplianceFramework,
    ControlStatus,
    ComplianceControl,
    ComplianceAssessment,
    HIPAASafeguardMetric,
    Vulnerability,
    VulnerabilityTrend,
    RiskAssessmentCell,
    ComplianceAgentTask,
    AIComplianceConfig,
)

from .service import (
    ComplianceService,
    VulnerabilityService,
    SecuritySearchService,
    DashboardService,
)

__all__ = [
    "RiskLevel",
    "ComplianceFramework",
    "ControlStatus",
    "ComplianceControl",
    "ComplianceAssessment",
    "HIPAASafeguardMetric",
    "Vulnerability",
    "VulnerabilityTrend",
    "RiskAssessmentCell",
    "ComplianceAgentTask",
    "AIComplianceConfig",
    "ComplianceService",
    "VulnerabilityService",
    "SecuritySearchService",
    "DashboardService",
]
