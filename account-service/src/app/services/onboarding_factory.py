"""Factory for Creating Cloud Onboarding Strategy Instances"""

from typing import Dict, Type, Optional
from app.core.logging import get_logger
from app.core.enums import CloudProvider
from app.core.exceptions import ProviderNotSupportedError
from app.services.base_onboarding_strategy import CloudOnboardingStrategy
from app.services.aws_onboarding_strategy import AwsOnboardingStrategy

logger = get_logger(__name__)


class OnboardingStrategyFactory:
    """
    Factory for creating cloud provider onboarding strategy instances.
    
    This ensures loose coupling between endpoints and provider-specific logic.
    New providers can be added by registering their strategy class.
    """
    
    _strategies: Dict[str, Type[CloudOnboardingStrategy]] = {
        CloudProvider.AWS.value: AwsOnboardingStrategy,
        # CloudProvider.AZURE.value: AzureOnboardingStrategy,
        # CloudProvider.GCP.value: GcpOnboardingStrategy,
    }
    
    _instances: Dict[str, CloudOnboardingStrategy] = {}
    
    @classmethod
    def create_strategy(
        cls,
        provider: str
    ) -> CloudOnboardingStrategy:
        """
        Create or retrieve a strategy instance for the given provider.
        
        Instances are cached to avoid repeated initialization.
        
        Args:
            provider: Cloud provider name ('aws', 'azure', 'gcp')
            
        Returns:
            CloudOnboardingStrategy: The strategy instance
            
        Raises:
            ProviderNotSupportedError: If provider is not registered
        """
        
        provider_lower = provider.lower()
        
        # Check if provider is supported
        if provider_lower not in cls._strategies:
            raise ProviderNotSupportedError(
                provider_lower,
                CloudProvider.list_providers()
            )
        
        # Return cached instance if available
        if provider_lower in cls._instances:
            logger.debug(
                f"Returning cached strategy instance",
                extra={"provider": provider_lower}
            )
            return cls._instances[provider_lower]
        
        # Create new instance
        strategy_class = cls._strategies[provider_lower]
        
        try:
            instance = strategy_class()
            cls._instances[provider_lower] = instance
            
            logger.info(
                f"Strategy instance created",
                extra={"provider": provider_lower}
            )
            
            return instance
        
        except Exception as e:
            logger.error(
                f"Failed to create strategy instance: {str(e)}",
                extra={"provider": provider_lower},
                exc_info=True
            )
            raise
    
    @classmethod
    def register_strategy(
        cls,
        provider: str,
        strategy_class: Type[CloudOnboardingStrategy]
    ) -> None:
        """
        Register a new strategy class for a provider.
        
        This allows adding new cloud providers without modifying the factory.
        
        Args:
            provider: Cloud provider name
            strategy_class: The strategy class to register
        """
        
        provider_lower = provider.lower()
        cls._strategies[provider_lower] = strategy_class
        
        # Clear cached instance for this provider
        if provider_lower in cls._instances:
            del cls._instances[provider_lower]
        
        logger.info(
            f"Strategy registered",
            extra={
                "provider": provider_lower,
                "class": strategy_class.__name__
            }
        )
    
    @classmethod
    def get_supported_providers(cls) -> list:
        """Get list of supported providers"""
        return list(cls._strategies.keys())
    
    @classmethod
    def clear_cache(cls) -> None:
        """Clear all cached strategy instances"""
        cls._instances.clear()
        logger.debug("Strategy instance cache cleared")
