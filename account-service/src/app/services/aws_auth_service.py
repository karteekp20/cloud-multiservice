"""AWS Authentication Service

Manages AWS credentials and session creation for verified accounts.
Uses stored account details (role_arn, external_id, account_id) to establish
authenticated sessions for inventory, cost analysis, and other operations.
"""

import boto3
from typing import Dict, Any, Optional
from datetime import datetime, UTC
from botocore.exceptions import ClientError

from app.models import CloudAccount
from app.core.logging import get_logger
from app.core.config import settings


logger = get_logger(__name__)


class AwsAuthService:
    """
    Handles AWS authentication and credential management.
    
    Provides methods to:
    - Get temporary credentials for verified accounts
    - Create boto3 clients/resources with verified account credentials
    - Validate credential access
    """
    
    def __init__(self):
        """Initialize AWS STS client with service credentials."""
        region = settings.AWS_REGION or 'us-east-1'
        self.sts_client = boto3.client('sts', region_name=region)
        self.service_account_id = settings.AWS_ACCOUNT_ID
    
    def get_verified_account_credentials(
        self,
        account: CloudAccount,
        session_name: str = "AccountService",
        duration_seconds: int = 3600
    ) -> Optional[Dict[str, Any]]:
        """
        Assume role in verified customer AWS account.
        
        Args:
            account: CloudAccount model with verified credentials
            session_name: Name for the assumed role session
            duration_seconds: Session duration (default 1 hour)
        
        Returns:
            Dict with credentials or None if assumption fails
            {
                'access_key': str,
                'secret_key': str,
                'session_token': str,
                'expires_at': datetime,
                'role_arn': str,
                'account_id': str
            }
        
        Raises:
            ValueError: If account is not verified or missing required fields
            ClientError: If role assumption fails
        """
        
        # Validate account is verified
        if account.onboarding_status.value != 'verified':
            raise ValueError(
                f"Account {account.id} is not verified. "
                f"Status: {account.onboarding_status.value}"
            )
        
        # Validate required fields
        if not account.role_arn:
            raise ValueError(f"Account {account.id} missing role_arn")
        
        if not account.external_account_id:
            raise ValueError(f"Account {account.id} missing external_account_id")
        
        logger.info(
            "Assuming role for verified account",
            extra={
                "account_id": account.id,
                "role_arn": account.role_arn,
                "session_name": session_name
            }
        )
        
        try:
            assume_role_params = {
                'RoleArn': account.role_arn,
                'RoleSessionName': session_name,
                'DurationSeconds': duration_seconds
            }
            
            # Add external ID if it exists
            if account.external_id:
                assume_role_params['ExternalId'] = account.external_id
            
            response = self.sts_client.assume_role(**assume_role_params)
            
            credentials = response['Credentials']
            
            logger.info(
                "Successfully assumed role",
                extra={
                    "account_id": account.id,
                    "expires_at": credentials['Expiration'].isoformat()
                }
            )
            
            return {
                'access_key': credentials['AccessKeyId'],
                'secret_key': credentials['SecretAccessKey'],
                'session_token': credentials['SessionToken'],
                'expires_at': credentials['Expiration'],
                'role_arn': account.role_arn,
                'account_id': account.external_account_id
            }
        
        except ClientError as e:
            error_code = e.response['Error']['Code']
            logger.error(
                f"Failed to assume role: {error_code}",
                extra={
                    "account_id": account.id,
                    "role_arn": account.role_arn,
                    "error_message": e.response['Error']['Message']
                }
            )
            raise
    
    def get_ec2_client(
        self,
        account: CloudAccount,
        region: str = 'us-east-1'
    ) -> Optional[Any]:
        """
        Get boto3 EC2 client authenticated with verified account credentials.
        
        Args:
            account: Verified CloudAccount
            region: AWS region for the client
        
        Returns:
            boto3 EC2 client or None if authentication fails
        """
        try:
            credentials = self.get_verified_account_credentials(
                account,
                session_name="EC2Service"
            )
            
            ec2_client = boto3.client(
                'ec2',
                region_name=region,
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            logger.debug(
                "EC2 client created",
                extra={"account_id": account.id, "region": region}
            )
            
            return ec2_client
        
        except Exception as e:
            logger.error(
                f"Failed to create EC2 client: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            return None
    
    def get_s3_client(
        self,
        account: CloudAccount
    ) -> Optional[Any]:
        """
        Get boto3 S3 client authenticated with verified account credentials.
        
        Args:
            account: Verified CloudAccount
        
        Returns:
            boto3 S3 client or None if authentication fails
        """
        try:
            credentials = self.get_verified_account_credentials(
                account,
                session_name="S3Service"
            )
            
            s3_client = boto3.client(
                's3',
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            logger.debug("S3 client created", extra={"account_id": account.id})
            
            return s3_client
        
        except Exception as e:
            logger.error(
                f"Failed to create S3 client: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            return None
    
    def get_rds_client(
        self,
        account: CloudAccount,
        region: str = 'us-east-1'
    ) -> Optional[Any]:
        """
        Get boto3 RDS client authenticated with verified account credentials.
        
        Args:
            account: Verified CloudAccount
            region: AWS region for the client
        
        Returns:
            boto3 RDS client or None if authentication fails
        """
        try:
            credentials = self.get_verified_account_credentials(
                account,
                session_name="RDSService"
            )
            
            rds_client = boto3.client(
                'rds',
                region_name=region,
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            logger.debug(
                "RDS client created",
                extra={"account_id": account.id, "region": region}
            )
            
            return rds_client
        
        except Exception as e:
            logger.error(
                f"Failed to create RDS client: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            return None
    
    def get_iam_client(
        self,
        account: CloudAccount
    ) -> Optional[Any]:
        """
        Get boto3 IAM client authenticated with verified account credentials.
        
        Args:
            account: Verified CloudAccount
        
        Returns:
            boto3 IAM client or None if authentication fails
        """
        try:
            credentials = self.get_verified_account_credentials(
                account,
                session_name="IAMService"
            )
            
            iam_client = boto3.client(
                'iam',
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            logger.debug("IAM client created", extra={"account_id": account.id})
            
            return iam_client
        
        except Exception as e:
            logger.error(
                f"Failed to create IAM client: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            return None
    
    def get_cloudformation_client(
        self,
        account: CloudAccount,
        region: str = 'us-east-1'
    ) -> Optional[Any]:
        """
        Get boto3 CloudFormation client authenticated with verified account credentials.
        
        Args:
            account: Verified CloudAccount
            region: AWS region for the client
        
        Returns:
            boto3 CloudFormation client or None if authentication fails
        """
        try:
            credentials = self.get_verified_account_credentials(
                account,
                session_name="CloudFormationService"
            )
            
            cf_client = boto3.client(
                'cloudformation',
                region_name=region,
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            logger.debug(
                "CloudFormation client created",
                extra={"account_id": account.id, "region": region}
            )
            
            return cf_client
        
        except Exception as e:
            logger.error(
                f"Failed to create CloudFormation client: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            return None
    
    def get_ce_client(
        self,
        account: CloudAccount,
        region: str = 'us-east-1'
    ) -> Optional[Any]:
        """
        Get boto3 Cost Explorer client authenticated with verified account credentials.
        
        Args:
            account: Verified CloudAccount
            region: AWS region for the client
        
        Returns:
            boto3 Cost Explorer client or None if authentication fails
        """
        try:
            credentials = self.get_verified_account_credentials(
                account,
                session_name="CostExplorerService"
            )
            
            ce_client = boto3.client(
                'ce',
                region_name=region,
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            logger.debug(
                "Cost Explorer client created",
                extra={"account_id": account.id, "region": region}
            )
            
            return ce_client
        
        except Exception as e:
            logger.error(
                f"Failed to create Cost Explorer client: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            return None
    
    def validate_account_access(
        self,
        account: CloudAccount
    ) -> bool:
        """
        Validate that we can successfully authenticate with a verified account.
        
        Attempts to assume role and call STS GetCallerIdentity to verify access.
        
        Args:
            account: CloudAccount to validate
        
        Returns:
            True if access is valid, False otherwise
        """
        try:
            credentials = self.get_verified_account_credentials(
                account,
                session_name="AccessValidation"
            )
            
            # Create STS client with assumed credentials
            sts = boto3.client(
                'sts',
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            # Call GetCallerIdentity to validate credentials
            response = sts.get_caller_identity()
            
            logger.info(
                "Account access validated",
                extra={
                    "account_id": account.id,
                    "caller_arn": response.get('Arn')
                }
            )
            
            return True
        
        except Exception as e:
            logger.error(
                f"Account access validation failed: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            return False
