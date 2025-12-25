"""Custom Exception Hierarchy for Cloud Onboarding"""

from typing import Optional, Dict, Any


class CloudOnboardingException(Exception):
    """Base exception for all cloud onboarding errors"""
    
    def __init__(
        self,
        message: str,
        error_code: str,
        provider: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.provider = provider
        self.details = details or {}
        super().__init__(self.message)


class ProviderNotSupportedError(CloudOnboardingException):
    """Raised when an unsupported cloud provider is requested"""
    
    def __init__(self, provider: str, supported_providers: list):
        message = f"Provider '{provider}' is not supported"
        super().__init__(
            message=message,
            error_code="PROVIDER_NOT_SUPPORTED",
            provider=provider,
            details={"supported_providers": supported_providers}
        )


class ProviderAuthenticationError(CloudOnboardingException):
    """Raised when cloud provider authentication fails"""
    
    def __init__(self, provider: str, reason: str, details: Optional[Dict] = None):
        message = f"{provider} authentication failed: {reason}"
        super().__init__(
            message=message,
            error_code="AUTH_FAILED",
            provider=provider,
            details=details or {}
        )


class InvalidOnboardingParametersError(CloudOnboardingException):
    """Raised when onboarding parameters are invalid"""
    
    def __init__(self, provider: str, missing_fields: list):
        message = f"{provider} onboarding requires: {', '.join(missing_fields)}"
        super().__init__(
            message=message,
            error_code="INVALID_PARAMETERS",
            provider=provider,
            details={"missing_fields": missing_fields}
        )


class RoleAssumptionError(CloudOnboardingException):
    """Raised when IAM role assumption fails (AWS-specific)"""
    
    def __init__(self, account_id: str, role_arn: str, reason: str):
        message = f"Failed to assume role {role_arn} in account {account_id}: {reason}"
        super().__init__(
            message=message,
            error_code="ROLE_ASSUMPTION_FAILED",
            provider="aws",
            details={
                "account_id": account_id,
                "role_arn": role_arn,
                "reason": reason
            }
        )


class ResourceDiscoveryError(CloudOnboardingException):
    """Raised when resource discovery fails"""
    
    def __init__(self, provider: str, resource_type: str, reason: str):
        message = f"Failed to discover {resource_type} resources in {provider}: {reason}"
        super().__init__(
            message=message,
            error_code="DISCOVERY_FAILED",
            provider=provider,
            details={
                "resource_type": resource_type,
                "reason": reason
            }
        )


class VerificationError(CloudOnboardingException):
    """Raised when account verification fails"""
    
    def __init__(self, provider: str, account_id: str, reason: str):
        message = f"Failed to verify {provider} account {account_id}: {reason}"
        super().__init__(
            message=message,
            error_code="VERIFICATION_FAILED",
            provider=provider,
            details={
                "account_id": account_id,
                "reason": reason
            }
        )


class ConfigurationError(CloudOnboardingException):
    """Raised when provider configuration is missing or invalid"""
    
    def __init__(self, provider: str, missing_config: list):
        message = f"Missing {provider} configuration: {', '.join(missing_config)}"
        super().__init__(
            message=message,
            error_code="CONFIG_ERROR",
            provider=provider,
            details={"missing_config": missing_config}
        )
