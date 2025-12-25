"""Account Routes"""

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
import uuid

from app.core.logging import get_logger
from app.core.database import get_db
# Schemas - will implement when DB is ready
# from app.schemas import (
#     AwsOnboardingRequest,
#     AwsOnboardingResponse,
#     AwsResourceDiscoveryResponse,
#     CloudAccountResponse,
#     CloudAccountListResponse,
#     OnboardingStatusResponse,
#     DiscoveredResourceListResponse
# )
from app.services.aws_service import AwsService

logger = get_logger(__name__)
router = APIRouter(prefix="/api/v1/accounts", tags=["accounts"])

# Initialize AWS service
aws_service = AwsService()


# ==================== AWS Onboarding ====================

@router.post("/onboard/aws")
async def onboard_aws_account(
    account_name: str,
    account_identifier: str,
    contact_email: str,
    aws_account_number: str,
    aws_role_name: str = "OnboardingServiceRole"
):
    """
    Start AWS account onboarding process
    
    Customer provides their AWS account ID and we generate:
    1. CloudFormation template for IAM role
    2. Onboarding token
    3. Instructions
    """
    
    logger.info(
        f"Starting AWS account onboarding",
        extra={
            "account_name": account_name,
            "aws_account": aws_account_number
        }
    )
    
    try:
        # Generate external ID
        external_id = str(uuid.uuid4())
        
        # Generate CloudFormation template
        cf_template = aws_service.generate_cloudformation_template(
            external_id=external_id,
            role_name=aws_role_name
        )
        
        # Generate onboarding token
        token = str(uuid.uuid4())
        account_id = str(uuid.uuid4())
        
        # Generate CloudFormation URL
        cf_url = (
            f"https://console.aws.amazon.com/cloudformation/home"
            f"#/stacks/quickcreate"
            f"?stackName=OnboardingServiceRole"
        )
        
        instructions = f"""
AWS Account Onboarding Instructions:

1. Click the CloudFormation link below
2. Review the template (creates an IAM role)
3. Click "Create Stack"
4. Wait for stack creation (2-3 minutes)
5. Provide your role ARN when prompted

Your onboarding token: {token}

Once the stack is created, your AWS account will be onboarded and we'll discover your resources.
        """
        
        response = {
            "status": "pending",
            "account_id": account_id,
            "token": token,
            "cloudformation_url": cf_url,
            "cloudformation_template": cf_template,
            "instructions": instructions.strip(),
            "estimated_time_minutes": 5
        }
        
        logger.info(
            f"AWS onboarding started",
            extra={
                "account_id": account_id,
                "aws_account": aws_account_number,
                "token": token
            }
        )
        
        return response
    
    except Exception as e:
        logger.error(
            f"AWS onboarding failed: {str(e)}",
            extra={"aws_account": aws_account_number},
            exc_info=True
        )
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/verify/aws/{account_id}")
async def verify_aws_account(
    account_id: str,
    aws_account_number: str = Query(...),
    aws_role_arn: str = Query(...),
    external_id: str = Query(None)
):
    """
    Verify AWS account and assume role
    
    This endpoint:
    1. Tests the AssumeRole call
    2. Discovers resources
    3. Marks account as verified
    """
    
    logger.info(
        f"Verifying AWS account",
        extra={
            "account_id": account_id,
            "aws_account": aws_account_number,
            "role_arn": aws_role_arn
        }
    )
    
    try:
        # Extract role name from ARN
        # Format: arn:aws:iam::123456789012:role/RoleName
        role_name = aws_role_arn.split('/')[-1]
        
        # Try to assume the role (this verifies setup)
        credentials = aws_service.assume_customer_role(
            aws_account_number,
            role_name,
            external_id
        )
        
        logger.info(
            f"Successfully assumed AWS role",
            extra={"account_id": account_id}
        )
        
        # Discover resources
        resources = await aws_service.discover_resources(
            aws_account_number,
            role_name,
            external_id
        )
        
        logger.info(
            f"AWS account verified and resources discovered",
            extra={
                "account_id": account_id,
                "resources_count": len(resources.get('ec2_instances', []))
            }
        )
        
        return {
            "status": "verified",
            "account_id": account_id,
            "message": "AWS account successfully onboarded",
            "resources_discovered": resources['summary']
        }
    
    except Exception as e:
        logger.error(
            f"AWS verification failed: {str(e)}",
            extra={"account_id": account_id},
            exc_info=True
        )
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Account Management ====================

@router.get("/")
async def list_accounts(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """List all cloud accounts"""
    from app.models import CloudAccount
    from sqlalchemy import select, func
    
    # Get total count
    result = await db.execute(select(func.count(CloudAccount.id)))
    total = result.scalar() or 0
    
    # Get paginated accounts
    query = select(CloudAccount).offset(skip).limit(limit)
    result = await db.execute(query)
    accounts = result.scalars().all()
    
    return {
        "total": total,
        "accounts": [
            {
                "id": str(a.id),
                "account_name": a.account_name,
                "account_identifier": a.account_identifier,
                "contact_email": a.contact_email,
                "provider": a.provider,
                "external_account_id": a.external_account_id,
                "onboarding_status": a.onboarding_status,
                "organization_name": a.organization_name,
                "is_active": a.is_active,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in accounts
        ]
    }


@router.get("/{account_id}")
async def get_account(account_id: str):
    """Get specific cloud account"""
    
    # TODO: Connect to database
    raise HTTPException(status_code=404, detail="Account not found")


@router.get("/{account_id}/resources")
async def get_account_resources(account_id: str):
    """Get discovered resources for an account"""
    
    # TODO: Connect to database
    raise HTTPException(status_code=404, detail="Account not found")


@router.get("/{account_id}/status")
async def get_onboarding_status(account_id: str):
    """Get onboarding status"""
    
    # TODO: Connect to database
    raise HTTPException(status_code=404, detail="Account not found")


@router.delete("/{account_id}")
async def delete_account(
    account_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete/revoke a cloud account"""
    
    from app.repositories.cloud_account_repository import CloudAccountRepository
    
    logger.info(
        "Account deletion request",
        extra={"account_id": account_id}
    )
    
    try:
        repo = CloudAccountRepository(db)
        success = await repo.delete(account_id)
        
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Account {account_id} not found"
            )
        
        logger.info(
            "Account deleted",
            extra={"account_id": account_id}
        )
        
        return {
            "status": "deleted",
            "account_id": account_id,
            "message": "Account deleted successfully"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Failed to delete account {account_id}: {str(e)}",
            exc_info=True
        )
        raise HTTPException(
            status_code=500,
            detail=f"Failed to delete account: {str(e)}"
        )
