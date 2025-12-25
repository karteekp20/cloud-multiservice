"""Cloud Account Onboarding Routes"""

from fastapi import APIRouter, HTTPException, Query, Body
from typing import Optional, Dict, Any
from pydantic import BaseModel
from sqlalchemy import select

from app.core.logging import get_logger
from app.core.exceptions import CloudOnboardingException, ProviderNotSupportedError
from app.services.onboarding_factory import OnboardingStrategyFactory
from app.services.aws_onboarding_strategy import (
    AwsOnboardingRequest,
    AwsVerificationRequest
)

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/onboarding", tags=["onboarding"])

# Import CloudFormation service
from app.services.cloudformation_service import CloudFormationService
cf_service = CloudFormationService()


class OnboardingRequest(BaseModel):
    """Request body for onboarding initiation"""
    account_name: str
    account_identifier: str
    contact_email: str
    aws_account_number: Optional[str] = None
    aws_role_name: Optional[str] = None


class VerificationRequest(BaseModel):
    """Request body for account verification"""
    aws_account_number: Optional[str] = None
    aws_role_arn: Optional[str] = None
    external_id: Optional[str] = None


# ==================== Unified Onboarding Endpoints ====================

@router.post("/{provider}/initiate")
async def initiate_onboarding(
    provider: str,
    request: OnboardingRequest
):
    """
    Initiate cloud account onboarding for any supported provider.
    
    Args:
        provider: Cloud provider ('aws', 'azure', 'gcp')
        account_name: Customer-friendly account name
        account_identifier: Unique identifier for the account
        contact_email: Contact email for the account
        **provider_params: Provider-specific parameters
        
    Returns:
        Onboarding response with status, token, and instructions
    """
    
    logger.info(
        "Onboarding initiation request",
        extra={
            "provider": provider,
            "account_name": request.account_name
        }
    )
    
    try:
        # Get the strategy for the provider
        strategy = OnboardingStrategyFactory.create_strategy(provider)
        
        # Build provider-specific request
        if provider.lower() == "aws":
            aws_req = AwsOnboardingRequest(
                account_name=request.account_name,
                account_identifier=request.account_identifier,
                contact_email=request.contact_email,
                aws_account_number=request.aws_account_number,
                aws_role_name=request.aws_role_name or "OnboardingServiceRole"
            )
        else:
            # Azure, GCP would have their own request classes
            raise ProviderNotSupportedError(
                provider,
                OnboardingStrategyFactory.get_supported_providers()
            )
        
        # Initiate onboarding
        response = await strategy.initiate_onboarding(aws_req)
        
        logger.info(
            "Onboarding initiated successfully",
            extra={
                "provider": provider,
                "account_id": response.account_id
            }
        )
        
        return response.dict()
    
    except ProviderNotSupportedError as e:
        logger.warning(
            f"Unsupported provider: {str(e)}",
            extra={"provider": provider}
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": e.error_code,
                "message": e.message,
                "supported_providers": OnboardingStrategyFactory.get_supported_providers()
            }
        )
    
    except CloudOnboardingException as e:
        logger.error(
            f"Onboarding error: {str(e)}",
            extra={"provider": provider},
            exc_info=True
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": e.error_code,
                "message": e.message,
                "provider": e.provider
            }
        )
    
    except Exception as e:
        logger.error(
            f"Unexpected error during onboarding: {str(e)}",
            extra={"provider": provider},
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during onboarding"
        )


@router.post("/{provider}/verify/{onboarding_token}")
async def verify_account_by_token(
    provider: str,
    onboarding_token: str,
    verify_req: VerificationRequest
):
    """
    Verify cloud account using onboarding token.
    
    This is the main verification endpoint customers call after completing
    CloudFormation setup. It looks up the account by token and verifies it.
    
    Args:
        provider: Cloud provider ('aws', 'azure', 'gcp')
        onboarding_token: The token provided during onboarding initiation
        verify_req: Verification request body with provider-specific parameters
        
    Returns:
        Verification response with status and discovered resources
    """
    
    logger.info(
        "Account verification request by token",
        extra={
            "provider": provider,
            "token_prefix": onboarding_token[:8]
        }
    )
    
    try:
        # Look up account by onboarding token
        from app.models import CloudAccount
        from app.core.database import async_session
        
        async with async_session() as session:
            stmt = select(CloudAccount).where(
                CloudAccount.onboarding_token == onboarding_token
            )
            result = await session.execute(stmt)
            cloud_account = result.scalar_one_or_none()
            
            if not cloud_account:
                logger.warning(
                    "Account not found with token",
                    extra={"token_prefix": onboarding_token[:8]}
                )
                raise HTTPException(
                    status_code=404,
                    detail="Account not found. Invalid or expired token."
                )
            
            account_id = str(cloud_account.id)
            aws_account_number = cloud_account.external_account_id
        
        # Get the strategy for the provider
        strategy = OnboardingStrategyFactory.create_strategy(provider)
        
        # Build provider-specific verification request
        if provider.lower() == "aws":
            # For AWS, we need specific parameters
            aws_role_arn = verify_req.aws_role_arn
            external_id = verify_req.external_id or cloud_account.external_id
            
            if not aws_role_arn:
                raise HTTPException(
                    status_code=400,
                    detail="Missing required AWS parameter: aws_role_arn"
                )
            
            response = await strategy.verify_account(
                account_id=account_id,
                aws_account_number=aws_account_number,
                aws_role_arn=aws_role_arn,
                external_id=external_id
            )
        else:
            raise ProviderNotSupportedError(
                provider,
                OnboardingStrategyFactory.get_supported_providers()
            )
        
        logger.info(
            "Account verified successfully",
            extra={
                "provider": provider,
                "account_id": account_id
            }
        )
        
        return response.dict()
    
    except HTTPException:
        raise
    except ProviderNotSupportedError as e:
        logger.warning(
            f"Unsupported provider: {str(e)}",
            extra={"provider": provider}
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": e.error_code,
                "message": e.message
            }
        )
    
    except CloudOnboardingException as e:
        logger.error(
            f"Verification error: {str(e)}",
            extra={"provider": provider},
            exc_info=True
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": e.error_code,
                "message": e.message,
                "provider": e.provider
            }
        )
    
    except Exception as e:
        logger.error(
            f"Unexpected error during verification: {str(e)}",
            extra={"provider": provider},
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during verification"
        )


@router.post("/{provider}/verify/{account_id}")
async def verify_account(
    provider: str,
    account_id: str,
    verify_req: VerificationRequest
):
    """
    Alternative verification endpoint using account ID directly.
    
    Args:
        provider: Cloud provider ('aws', 'azure', 'gcp')
        account_id: The cloud account ID to verify
        verify_req: Verification request body with provider-specific parameters
        
    Returns:
        Verification response with status and discovered resources
    """
    
    logger.info(
        "Account verification request by ID",
        extra={
            "provider": provider,
            "account_id": account_id
        }
    )
    
    try:
        # Get the strategy for the provider
        strategy = OnboardingStrategyFactory.create_strategy(provider)
        
        # Build provider-specific verification request
        if provider.lower() == "aws":
            # For AWS, we need specific parameters
            aws_account_number = verify_req.aws_account_number
            aws_role_arn = verify_req.aws_role_arn
            external_id = verify_req.external_id
            
            if not aws_account_number or not aws_role_arn:
                raise HTTPException(
                    status_code=400,
                    detail="Missing required AWS parameters: aws_account_number, aws_role_arn"
                )
            
            response = await strategy.verify_account(
                account_id=account_id,
                aws_account_number=aws_account_number,
                aws_role_arn=aws_role_arn,
                external_id=external_id
            )
        else:
            raise ProviderNotSupportedError(
                provider,
                OnboardingStrategyFactory.get_supported_providers()
            )
        
        logger.info(
            "Account verified successfully",
            extra={
                "provider": provider,
                "account_id": account_id
            }
        )
        
        return response.dict()
    
    except HTTPException:
        raise
    except ProviderNotSupportedError as e:
        logger.warning(
            f"Unsupported provider: {str(e)}",
            extra={"provider": provider}
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": e.error_code,
                "message": e.message
            }
        )
    
    except CloudOnboardingException as e:
        logger.error(
            f"Verification error: {str(e)}",
            extra={"provider": provider, "account_id": account_id},
            exc_info=True
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": e.error_code,
                "message": e.message,
                "provider": e.provider
            }
        )
    
    except Exception as e:
        logger.error(
            f"Unexpected error during verification: {str(e)}",
            extra={"provider": provider, "account_id": account_id},
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during verification"
        )


@router.delete("/{provider}/revoke/{account_id}")
async def revoke_account_access(
    provider: str,
    account_id: str
):
    """
    Revoke access to a cloud account.
    
    Args:
        provider: Cloud provider ('aws', 'azure', 'gcp')
        account_id: The cloud account ID to revoke
        
    Returns:
        Success/failure response
    """
    
    logger.info(
        "Account revocation request",
        extra={
            "provider": provider,
            "account_id": account_id
        }
    )
    
    try:
        # Get the strategy for the provider
        strategy = OnboardingStrategyFactory.create_strategy(provider)
        
        # Revoke access
        success = await strategy.revoke_access(account_id)
        
        if not success:
            raise HTTPException(
                status_code=400,
                detail="Failed to revoke account access"
            )
        
        logger.info(
            "Account access revoked",
            extra={
                "provider": provider,
                "account_id": account_id
            }
        )
        
        return {
            "status": "revoked",
            "account_id": account_id,
            "message": f"{provider.upper()} account access revoked successfully"
        }
    
    except CloudOnboardingException as e:
        logger.error(
            f"Revocation error: {str(e)}",
            extra={"provider": provider, "account_id": account_id},
            exc_info=True
        )
        raise HTTPException(
            status_code=400,
            detail={
                "error": e.error_code,
                "message": e.message
            }
        )
    
    except Exception as e:
        logger.error(
            f"Unexpected error during revocation: {str(e)}",
            extra={"provider": provider, "account_id": account_id},
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail="An unexpected error occurred during revocation"
        )


# ==================== CloudFormation Stack Check ====================

@router.get("/{provider}/stack-status/{onboarding_token}")
async def check_cloudformation_stack(
    provider: str,
    onboarding_token: str
):
    """
    Check CloudFormation stack status and get Role ARN.
    
    Called by UI to auto-discover Role ARN from CloudFormation outputs.
    
    Args:
        provider: Cloud provider ('aws', 'azure', 'gcp')
        onboarding_token: Onboarding token from account creation
        
    Returns:
        Stack status, outputs, and role_arn if available
    """
    from app.models import CloudAccount
    from app.core.database import async_session
    from sqlalchemy import select
    
    logger.info(
        "CloudFormation stack status check",
        extra={"provider": provider, "token": onboarding_token}
    )
    
    try:
        # Get account by token
        async with async_session() as session:
            stmt = select(CloudAccount).where(
                CloudAccount.onboarding_token == onboarding_token
            )
            result = await session.execute(stmt)
            account = result.scalar_one_or_none()
            
            if not account:
                raise HTTPException(
                    status_code=404,
                    detail="Onboarding token not found"
                )
        
        # Check stack status (AWS only for now)
        if provider.lower() != "aws":
            raise HTTPException(
                status_code=400,
                detail=f"Stack status check not yet supported for {provider}"
            )
        
        # Get CloudFormation stack outputs
        stack_info = cf_service.check_stack_status(
            str(account.id),
            account.external_account_id,
            stack_name="OnboardingServiceRole"
        )
        
        logger.info(
            "CloudFormation stack status retrieved",
            extra={"token": onboarding_token, "status": stack_info.get("status")}
        )
        
        return stack_info
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to check CloudFormation stack: {str(e)}",
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to check stack status: {str(e)}"
        )


# ==================== Health Check ====================

@router.get("/providers/supported")
async def get_supported_providers():
    """Get list of supported cloud providers"""
    return {
        "supported_providers": OnboardingStrategyFactory.get_supported_providers()
    }
