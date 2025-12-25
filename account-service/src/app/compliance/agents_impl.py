"""
Real Agentic AI Implementation with Multi-Model LLM Support
Implements actual compliance checking agents using Claude, GPT-4, or Gemini
"""

import json
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime

from .llm_provider import UniversalLLMClient, ModelTier, get_llm_client
from .models import ComplianceFramework, RiskLevel, ControlStatus
from app.core.logging import get_logger

logger = get_logger(__name__)


class ComplianceAgentBase:
    """Base class for compliance agents with real LLM integration"""

    def __init__(
        self,
        agent_name: str,
        framework: ComplianceFramework,
        model_tier: ModelTier = ModelTier.BALANCED
    ):
        self.agent_name = agent_name
        self.framework = framework
        self.llm = get_llm_client(tier=model_tier)
        self.llm_calls = 0
        self.total_tokens = 0

    async def analyze_resource(
        self,
        resource: Dict[str, Any],
        control: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Analyze a single resource against a compliance control

        Args:
            resource: Cloud resource configuration
            control: Compliance control definition

        Returns:
            Analysis result with compliance status and findings
        """
        self.llm_calls += 1

        system_prompt = f"""You are a {self.framework.value.upper()} compliance expert.
Analyze cloud resources for compliance violations.

Return your response as a JSON object with this structure:
{{
    "compliant": boolean,
    "risk_level": "critical|high|medium|low",
    "findings": ["list of specific findings"],
    "remediation_steps": ["list of remediation steps"],
    "confidence_score": float (0-100)
}}
"""

        prompt = f"""
Compliance Control: {control.get('control_id')} - {control.get('title')}
Requirement: {control.get('requirement')}

Resource to Analyze:
Type: {resource.get('resource_type')}
Name: {resource.get('resource_name')}
Configuration:
{json.dumps(resource.get('resource_config', {}), indent=2)}

Tags:
{json.dumps(resource.get('tags', {}), indent=2)}

Analyze this resource for compliance with the control above.
Focus on specific misconfigurations or policy violations.
"""

        response_schema = {
            "compliant": "boolean",
            "risk_level": "string (critical|high|medium|low)",
            "findings": ["array of strings"],
            "remediation_steps": ["array of strings"],
            "confidence_score": "float"
        }

        try:
            result = await self.llm.generate_structured(
                prompt=prompt,
                response_schema=response_schema,
                system_prompt=system_prompt
            )

            return {
                "control_id": control.get('control_id'),
                "resource_id": resource.get('resource_id'),
                "resource_type": resource.get('resource_type'),
                **result
            }

        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return {
                "control_id": control.get('control_id'),
                "resource_id": resource.get('resource_id'),
                "resource_type": resource.get('resource_type'),
                "compliant": None,
                "risk_level": "unknown",
                "findings": [f"Analysis failed: {str(e)}"],
                "remediation_steps": [],
                "confidence_score": 0.0
            }

    async def batch_analyze_resources(
        self,
        resources: List[Dict[str, Any]],
        controls: List[Dict[str, Any]],
        max_concurrent: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple resources against multiple controls concurrently

        Args:
            resources: List of cloud resources
            controls: List of compliance controls
            max_concurrent: Maximum concurrent LLM calls

        Returns:
            List of analysis results
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def analyze_with_limit(resource, control):
            async with semaphore:
                return await self.analyze_resource(resource, control)

        # Create all analysis tasks
        tasks = []
        for resource in resources:
            for control in controls:
                # Only analyze if resource type matches control scope
                if self._should_analyze(resource, control):
                    tasks.append(analyze_with_limit(resource, control))

        # Run concurrently with limit
        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Filter out exceptions
        valid_results = [r for r in results if not isinstance(r, Exception)]

        logger.info(
            f"{self.agent_name}: Analyzed {len(resources)} resources against "
            f"{len(controls)} controls. Made {self.llm_calls} LLM calls."
        )

        return valid_results

    def _should_analyze(self, resource: Dict[str, Any], control: Dict[str, Any]) -> bool:
        """Determine if resource should be analyzed against control"""
        # You can add filtering logic here based on resource type, tags, etc.
        return True

    async def generate_summary(
        self,
        analysis_results: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Generate executive summary from analysis results

        Returns:
            Summary with overall score, critical findings, recommendations
        """
        self.llm_calls += 1

        system_prompt = f"""You are a {self.framework.value.upper()} compliance expert.
Generate an executive summary of compliance analysis results.

Return your response as a JSON object with this structure:
{{
    "overall_score": float (0-100),
    "risk_rating": "critical|high|medium|low",
    "total_controls_checked": int,
    "compliant_controls": int,
    "non_compliant_controls": int,
    "critical_findings": ["list of most critical findings"],
    "top_recommendations": ["list of priority remediation steps"],
    "summary": "brief executive summary paragraph"
}}
"""

        prompt = f"""
Analyze these compliance check results and provide an executive summary:

Total Results: {len(analysis_results)}

Results breakdown:
{json.dumps(analysis_results, indent=2)[:5000]}  # Limit to avoid token limits

Provide a comprehensive summary with actionable insights.
"""

        response_schema = {
            "overall_score": "float",
            "risk_rating": "string",
            "total_controls_checked": "int",
            "compliant_controls": "int",
            "non_compliant_controls": "int",
            "critical_findings": ["array of strings"],
            "top_recommendations": ["array of strings"],
            "summary": "string"
        }

        try:
            summary = await self.llm.generate_structured(
                prompt=prompt,
                response_schema=response_schema,
                system_prompt=system_prompt
            )

            return summary

        except Exception as e:
            logger.error(f"Summary generation failed: {e}")

            # Fallback to simple calculation
            compliant_count = sum(1 for r in analysis_results if r.get('compliant'))
            total = len(analysis_results)

            return {
                "overall_score": (compliant_count / total * 100) if total > 0 else 0,
                "risk_rating": "unknown",
                "total_controls_checked": total,
                "compliant_controls": compliant_count,
                "non_compliant_controls": total - compliant_count,
                "critical_findings": ["Summary generation failed"],
                "top_recommendations": ["Manual review required"],
                "summary": f"Automated analysis completed. {compliant_count}/{total} controls passed."
            }


class HIPAAComplianceAgent(ComplianceAgentBase):
    """HIPAA Compliance Agent"""

    def __init__(self, agent_name: str = "HIPAAAgent"):
        super().__init__(agent_name, ComplianceFramework.HIPAA)

    async def check_encryption_at_rest(
        self,
        resources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Check HIPAA encryption at rest requirement (§164.312(a)(2)(iv))"""

        control = {
            "control_id": "HIPAA-164.312(a)(2)(iv)",
            "title": "Encryption and Decryption",
            "requirement": "Implement mechanism to encrypt and decrypt electronic protected health information"
        }

        # Filter to storage resources
        storage_resources = [
            r for r in resources
            if r.get('resource_type') in ['s3_bucket', 'rds_database', 'ebs_volume']
        ]

        return await self.batch_analyze_resources(storage_resources, [control])


class PCIDSSComplianceAgent(ComplianceAgentBase):
    """PCI-DSS Compliance Agent"""

    def __init__(self, agent_name: str = "PCIDSSAgent"):
        super().__init__(agent_name, ComplianceFramework.PCI_DSS)


class SOC2ComplianceAgent(ComplianceAgentBase):
    """SOC 2 Compliance Agent"""

    def __init__(self, agent_name: str = "SOC2Agent"):
        super().__init__(agent_name, ComplianceFramework.SOC2)


class GDPRComplianceAgent(ComplianceAgentBase):
    """GDPR Compliance Agent"""

    def __init__(self, agent_name: str = "GDPRAgent"):
        super().__init__(agent_name, ComplianceFramework.GDPR)


class VulnerabilityAssessmentAgent:
    """Agent for vulnerability and misconfiguration detection"""

    def __init__(self, model_tier: ModelTier = ModelTier.BALANCED):
        self.llm = get_llm_client(tier=model_tier)
        self.agent_name = "VulnerabilityAgent"

    async def scan_for_misconfigurations(
        self,
        resources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Scan resources for common security misconfigurations

        Returns:
            List of vulnerabilities found
        """
        system_prompt = """You are a cloud security expert specializing in vulnerability detection.
Analyze cloud resources for security misconfigurations, vulnerabilities, and risks.

Return your response as a JSON array of vulnerabilities:
[
    {
        "severity": "critical|high|medium|low",
        "title": "Brief vulnerability title",
        "description": "Detailed description",
        "affected_resource": "resource ID",
        "vulnerability_type": "misconfiguration|insecure_config|iam_issue|encryption_issue",
        "remediation": "How to fix this issue",
        "cve_id": "CVE ID if applicable, otherwise null"
    }
]
"""

        vulnerabilities = []

        # Process in batches to avoid token limits
        batch_size = 10
        for i in range(0, len(resources), batch_size):
            batch = resources[i:i+batch_size]

            prompt = f"""
Scan these cloud resources for security vulnerabilities and misconfigurations:

{json.dumps(batch, indent=2)}

Focus on:
1. Unencrypted data storage
2. Public access misconfiguration
3. Weak IAM policies
4. Missing security controls (MFA, logging, monitoring)
5. Insecure network configurations
6. Outdated software/patches

Return only the vulnerabilities found, empty array if none.
"""

            try:
                batch_vulns = await self.llm.generate_structured(
                    prompt=prompt,
                    response_schema=[{"vulnerability": "object"}],
                    system_prompt=system_prompt
                )

                if isinstance(batch_vulns, list):
                    vulnerabilities.extend(batch_vulns)

            except Exception as e:
                logger.error(f"Vulnerability scan failed for batch: {e}")

        logger.info(f"Found {len(vulnerabilities)} vulnerabilities across {len(resources)} resources")

        return vulnerabilities
