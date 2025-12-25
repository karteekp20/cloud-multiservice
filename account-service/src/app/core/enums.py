"""Enums for Cloud Providers and Onboarding"""

from enum import Enum


class CloudProvider(str, Enum):
    """Supported cloud providers"""
    
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"
    
    @classmethod
    def list_providers(cls) -> list:
        """Return list of all supported providers"""
        return [provider.value for provider in cls]


class OnboardingStatus(str, Enum):
    """Onboarding workflow status"""
    
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    VERIFIED = "verified"
    FAILED = "failed"
    REVOKED = "revoked"


class ResourceType(str, Enum):
    """Cloud resource types"""
    
    COMPUTE = "compute"
    STORAGE = "storage"
    DATABASE = "database"
    NETWORK = "network"
