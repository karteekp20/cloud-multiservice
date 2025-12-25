"""Abstract Base Strategy for Cloud Provider Onboarding"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from pydantic import BaseModel


class OnboardingRequest(BaseModel):
    """Base request model for onboarding"""
    
    account_name: str
    account_identifier: str
    contact_email: str


class VerificationRequest(BaseModel):
    """Base request model for verification"""
    
    account_id: str


class OnboardingResponse(BaseModel):
    """Base response model for onboarding"""
    
    status: str
    account_id: str
    message: str
    cloudformation_url: Optional[str] = None
    cloudformation_template: Optional[str] = None
    onboarding_token: Optional[str] = None
    external_id: Optional[str] = None
    
    class Config:
        extra = "allow"  # Allow additional fields from provider-specific implementations


class VerificationResponse(BaseModel):
    """Base response model for verification"""
    
    status: str
    account_id: str
    message: str


class CloudOnboardingStrategy(ABC):
    """
    Abstract base strategy for cloud provider onboarding.
    
    Each cloud provider (AWS, Azure, GCP) implements this interface
    to provide provider-specific onboarding logic.
    """
    
    def __init__(self):
        """Initialize the strategy with provider-specific configuration"""
        pass
    
    @abstractmethod
    async def validate_configuration(self) -> bool:
        """
        Validate that provider-specific configuration is available.
        
        Returns:
            bool: True if configuration is valid
            
        Raises:
            ConfigurationError: If required configuration is missing
        """
        pass
    
    @abstractmethod
    async def initiate_onboarding(
        self,
        request: OnboardingRequest
    ) -> OnboardingResponse:
        """
        Initiate the onboarding process for a customer account.
        
        Args:
            request: Onboarding request with customer details
            
        Returns:
            OnboardingResponse: Status, token, and instructions
            
        Raises:
            InvalidOnboardingParametersError: If parameters are invalid
            CloudOnboardingException: If onboarding fails
        """
        pass
    
    @abstractmethod
    async def verify_account(
        self,
        account_id: str,
        **kwargs
    ) -> VerificationResponse:
        """
        Verify the onboarded account and discover resources.
        
        Args:
            account_id: The cloud account ID
            **kwargs: Provider-specific verification parameters
            
        Returns:
            VerificationResponse: Verification status and resources
            
        Raises:
            VerificationError: If verification fails
        """
        pass
    
    @abstractmethod
    async def discover_resources(
        self,
        account_id: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Discover resources in the customer's cloud account.
        
        Args:
            account_id: The cloud account ID
            **kwargs: Provider-specific discovery parameters
            
        Returns:
            Dict: Discovered resources organized by type
            
        Raises:
            ResourceDiscoveryError: If discovery fails
        """
        pass
    
    @abstractmethod
    async def revoke_access(self, account_id: str) -> bool:
        """
        Revoke access to the customer's cloud account.
        
        Args:
            account_id: The cloud account ID
            
        Returns:
            bool: True if revocation succeeded
            
        Raises:
            CloudOnboardingException: If revocation fails
        """
        pass
    
    @abstractmethod
    def get_provider_name(self) -> str:
        """
        Get the provider name.
        
        Returns:
            str: The provider name (e.g., 'aws', 'azure', 'gcp')
        """
        pass
