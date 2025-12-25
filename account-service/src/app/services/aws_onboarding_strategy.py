"""AWS-specific Cloud Onboarding Strategy"""

import json
import uuid
import boto3
import base64
from typing import Dict, Any, Optional
from datetime import datetime, UTC

from app.core.logging import get_logger
from app.core.config import settings
from app.core.exceptions import (
    CloudOnboardingException,
    ConfigurationError,
    InvalidOnboardingParametersError,
    RoleAssumptionError,
    ResourceDiscoveryError,
    VerificationError
)
from app.services.base_onboarding_strategy import (
    CloudOnboardingStrategy,
    OnboardingRequest,
    VerificationRequest,
    OnboardingResponse,
    VerificationResponse
)

logger = get_logger(__name__)


class AwsOnboardingRequest(OnboardingRequest):
    """AWS-specific onboarding request"""
    
    aws_account_number: str
    aws_role_name: str = "OnboardingServiceRole"


class AwsVerificationRequest(VerificationRequest):
    """AWS-specific verification request"""
    
    aws_account_number: str
    aws_role_arn: str
    external_id: Optional[str] = None


class AwsOnboardingStrategy(CloudOnboardingStrategy):
    """
    AWS-specific implementation of cloud onboarding.
    
    Handles AssumeRole-based cross-account access with CloudFormation
    template generation for customer setup.
    """
    
    def __init__(self):
        """Initialize AWS clients and validate configuration"""
        super().__init__()
        self.provider_name = "aws"
        self._validate_aws_config()
        self._initialize_clients()
    
    def _validate_aws_config(self) -> None:
        """Validate required AWS configuration"""
        required_config = {
            "AWS_ACCOUNT_ID": settings.AWS_ACCOUNT_ID,
            "AWS_REGION": settings.AWS_REGION
        }
        
        missing = [k for k, v in required_config.items() if not v]
        if missing:
            raise ConfigurationError(self.provider_name, missing)
    
    def _initialize_clients(self) -> None:
        """Initialize AWS service clients"""
        region = settings.AWS_REGION or "us-east-1"

        try:
            self.sts_client = boto3.client("sts", region_name=region)
            self.ec2_client = boto3.client("ec2", region_name=region)
            self.s3_client = boto3.client("s3", region_name=region)
            self.rds_client = boto3.client("rds", region_name=region)
            self.iam_client = boto3.client("iam", region_name=region)
            self.lambda_client = boto3.client("lambda", region_name=region)
            self.sns_client = boto3.client("sns", region_name=region)
            self.sqs_client = boto3.client("sqs", region_name=region)
            self.ecs_client = boto3.client("ecs", region_name=region)

            logger.info(
                "AWS clients initialized successfully",
                extra={"region": region}
            )
        except Exception as e:
            logger.error(
                f"Failed to initialize AWS clients: {str(e)}",
                exc_info=True
            )
            raise ConfigurationError(self.provider_name, ["AWS_CREDENTIALS"])
    
    async def validate_configuration(self) -> bool:
        """Validate AWS configuration is correct"""
        try:
            # Try to get caller identity to verify credentials
            self.sts_client.get_caller_identity()
            logger.info("AWS configuration validated")
            return True
        except Exception as e:
            logger.error(f"AWS configuration validation failed: {str(e)}")
            raise ConfigurationError(
                self.provider_name,
                ["AWS_CREDENTIALS", "AWS_PERMISSIONS"]
            )
    
    async def initiate_onboarding(
        self,
        request: AwsOnboardingRequest
    ) -> OnboardingResponse:
        """
        Initiate AWS account onboarding.
        
        Generates CloudFormation template and onboarding token.
        """
        if not all([
            request.account_name,
            request.aws_account_number,
            request.contact_email
        ]):
            raise InvalidOnboardingParametersError(
                self.provider_name,
                ["account_name", "aws_account_number", "contact_email"]
            )
        
        try:
            # Generate security token
            external_id = str(uuid.uuid4())
            onboarding_token = str(uuid.uuid4())
            account_id = str(uuid.uuid4())
            
            # Generate CloudFormation template
            cf_template = self._generate_cloudformation_template(
                external_id=external_id,
                role_name=request.aws_role_name
            )
            
            # Generate CloudFormation quick-create URL
            cf_url = self._generate_cloudformation_url(cf_template)
            
            # Prepare instructions
            instructions = self._prepare_onboarding_instructions(
                onboarding_token,
                external_id
            )
            
            # Save account to database
            from app.models import CloudAccount, OnboardingState, CloudProvider
            from app.core.database import async_session
            from sqlalchemy import select
            
            async with async_session() as session:
                try:
                    # Check if account exists (including soft-deleted ones)
                    stmt = select(CloudAccount).where(
                        (CloudAccount.provider == CloudProvider.AWS) &
                        (CloudAccount.external_account_id == request.aws_account_number)
                    )
                    result = await session.execute(stmt)
                    existing_account = result.scalar_one_or_none()
                    
                    if existing_account:
                        # Update existing account (handle re-onboarding)
                        existing_account.account_name = request.account_name
                        existing_account.account_identifier = request.account_identifier
                        existing_account.contact_email = request.contact_email
                        existing_account.onboarding_status = OnboardingState.INITIATED
                        existing_account.onboarding_token = onboarding_token
                        existing_account.external_id = external_id
                        existing_account.onboarding_initiated_at = datetime.utcnow()
                        existing_account.verification_timeout_status = "pending"
                        existing_account.verification_attempt_count = 0
                        existing_account.is_active = True
                        existing_account.provider_config = {
                            "aws_role_name": request.aws_role_name
                        }
                        session.add(existing_account)
                        cloud_account = existing_account
                        logger.info(f"Re-onboarding existing account with ID: {cloud_account.id}")
                    else:
                        # Create new account
                        cloud_account = CloudAccount(
                            account_name=request.account_name,
                            account_identifier=request.account_identifier,
                            contact_email=request.contact_email,
                            provider=CloudProvider.AWS,
                            external_account_id=request.aws_account_number,
                            onboarding_status=OnboardingState.INITIATED,
                            onboarding_token=onboarding_token,
                            external_id=external_id,
                            onboarding_initiated_at=datetime.utcnow(),
                            verification_timeout_status="pending",
                            provider_config={
                                "aws_role_name": request.aws_role_name
                            }
                        )
                        session.add(cloud_account)
                        logger.info(f"Created new account with ID: {cloud_account.id}")
                    
                    await session.flush()
                    await session.commit()
                    logger.info(f"Account saved to DB with ID: {cloud_account.id}")
                except Exception as db_err:
                    await session.rollback()
                    logger.error(f"Failed to save account: {str(db_err)}", exc_info=True)
                    raise
            
            logger.info(
                "AWS onboarding initiated",
                extra={
                    "account_id": account_id,
                    "aws_account": request.aws_account_number,
                    "account_name": request.account_name,
                    "db_id": cloud_account.id
                }
            )
            
            return OnboardingResponse(
                status="pending",
                account_id=account_id,
                message="AWS account onboarding initiated",
                cloudformation_template=cf_template,
                cloudformation_url=cf_url,
                instructions=instructions,
                onboarding_token=onboarding_token,
                external_id=external_id,
                estimated_time_minutes=5
            )
        
        except InvalidOnboardingParametersError:
            raise
        except Exception as e:
            logger.error(
                f"AWS onboarding initiation failed: {str(e)}",
                extra={"aws_account": request.aws_account_number},
                exc_info=True
            )
            raise CloudOnboardingException(
                message=f"Failed to initiate AWS onboarding: {str(e)}",
                error_code="ONBOARDING_FAILED",
                provider=self.provider_name
            )
    
    async def verify_account(
        self,
        account_id: str,
        aws_account_number: str,
        aws_role_arn: str,
        external_id: Optional[str] = None,
        **kwargs
    ) -> VerificationResponse:
        """
        Verify AWS account by testing role assumption.
        
        Also discovers resources in the customer account and updates database.
        """
        try:
            # Extract role name from ARN
            role_name = aws_role_arn.split("/")[-1]
            
            # Test role assumption (verifies access)
            assumed_credentials = self._assume_customer_role(
                aws_account_number,
                role_name,
                external_id
            )
            
            # Discover resources
            resources = await self.discover_resources(
                account_id,
                aws_account_number=aws_account_number,
                role_name=role_name,
                external_id=external_id
            )
            
            # Update database with verification status
            from app.models import CloudAccount, OnboardingState
            from app.core.database import async_session
            from sqlalchemy import select
            
            async with async_session() as session:
                try:
                    # Find account by external_account_id (AWS account number)
                    stmt = select(CloudAccount).where(
                        CloudAccount.external_account_id == aws_account_number
                    )
                    result = await session.execute(stmt)
                    cloud_account = result.scalar_one_or_none()
                    
                    if not cloud_account:
                        raise VerificationError(
                            self.provider_name,
                            account_id,
                            "Cloud account not found in database"
                        )
                    
                    # Update account status
                    cloud_account.onboarding_status = OnboardingState.VERIFIED
                    cloud_account.role_arn = aws_role_arn
                    cloud_account.verified_at = datetime.utcnow()
                    cloud_account.verification_timeout_status = "completed"
                    cloud_account.last_resource_sync = datetime.utcnow()
                    cloud_account.resource_sync_status = "completed"
                    cloud_account.resources_count = sum([
                        len(resources.get("ec2_instances", [])),
                        len(resources.get("s3_buckets", [])),
                        len(resources.get("rds_databases", [])),
                        len(resources.get("vpcs", []))
                    ])
                    
                    session.add(cloud_account)
                    await session.flush()
                    
                    # Create onboarding status record for audit
                    from app.models import OnboardingStatus
                    status_record = OnboardingStatus(
                        cloud_account_id=cloud_account.id,
                        status=OnboardingState.VERIFIED,
                        status_message="AWS account successfully verified",
                        details=resources.get("summary", {})
                    )
                    session.add(status_record)
                    
                    await session.commit()
                    
                    logger.info(
                        "AWS account verified and database updated",
                        extra={
                            "account_id": account_id,
                            "aws_account": aws_account_number,
                            "db_id": cloud_account.id,
                            "resources_count": cloud_account.resources_count
                        }
                    )
                
                except Exception as db_err:
                    await session.rollback()
                    logger.error(
                        f"Failed to update account status: {str(db_err)}",
                        exc_info=True
                    )
                    raise VerificationError(
                        self.provider_name,
                        account_id,
                        f"Verification succeeded but database update failed: {str(db_err)}"
                    )
            
            return VerificationResponse(
                status="verified",
                account_id=account_id,
                message="AWS account successfully verified",
                resources_discovered=resources.get("summary", {})
            )
        
        except RoleAssumptionError:
            raise
        except VerificationError:
            raise
        except Exception as e:
            logger.error(
                f"AWS verification failed: {str(e)}",
                extra={"account_id": account_id},
                exc_info=True
            )
            raise VerificationError(
                self.provider_name,
                account_id,
                str(e)
            )
    
    async def discover_resources(
        self,
        account_id: str,
        aws_account_number: str,
        role_name: str,
        external_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Discover resources in AWS account.

        Discovers EC2, S3, RDS, VPCs, Networking, IAM, Lambda, Messaging, and Container resources.
        """
        logger.info(
            "Starting AWS resource discovery",
            extra={"aws_account": aws_account_number}
        )

        try:
            # Assume role to get temporary credentials
            credentials = self._assume_customer_role(
                aws_account_number,
                role_name,
                external_id
            )

            # Create AWS clients with assumed role credentials
            region = settings.AWS_REGION or "us-east-1"
            ec2 = boto3.client(
                "ec2",
                region_name=region,
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            s3 = boto3.client(
                "s3",
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            rds = boto3.client(
                "rds",
                region_name=region,
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            iam = boto3.client(
                "iam",
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            lambda_client = boto3.client(
                "lambda",
                region_name=region,
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            sns = boto3.client(
                "sns",
                region_name=region,
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            sqs = boto3.client(
                "sqs",
                region_name=region,
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            ecs = boto3.client(
                "ecs",
                region_name=region,
                aws_access_key_id=credentials["access_key"],
                aws_secret_access_key=credentials["secret_key"],
                aws_session_token=credentials["session_token"]
            )

            resources = {
                "account_id": aws_account_number,
                "timestamp": datetime.now(UTC).isoformat(),
                "ec2_instances": [],
                "s3_buckets": [],
                "rds_databases": [],
                "vpcs": [],
                "subnets": [],
                "security_groups": [],
                "route_tables": [],
                "internet_gateways": [],
                "nat_gateways": [],
                "iam_users": [],
                "iam_roles": [],
                "lambda_functions": [],
                "sns_topics": [],
                "sqs_queues": [],
                "ecs_clusters": [],
                "summary": {}
            }

            # Discover each resource type with error handling
            # Compute resources
            self._discover_ec2_instances(ec2, resources, aws_account_number)
            self._discover_lambda_functions(lambda_client, resources, aws_account_number)
            self._discover_ecs_clusters(ecs, resources, aws_account_number)

            # Storage resources
            self._discover_s3_buckets(s3, resources, aws_account_number)

            # Database resources
            self._discover_rds_databases(rds, resources, aws_account_number)

            # Networking resources
            self._discover_vpcs(ec2, resources, aws_account_number)
            self._discover_subnets(ec2, resources, aws_account_number)
            self._discover_security_groups(ec2, resources, aws_account_number)
            self._discover_route_tables(ec2, resources, aws_account_number)
            self._discover_internet_gateways(ec2, resources, aws_account_number)
            self._discover_nat_gateways(ec2, resources, aws_account_number)

            # IAM resources
            self._discover_iam_users(iam, resources, aws_account_number)
            self._discover_iam_roles(iam, resources, aws_account_number)

            # Messaging resources
            self._discover_sns_topics(sns, resources, aws_account_number)
            self._discover_sqs_queues(sqs, resources, aws_account_number)

            # Build summary
            resources["summary"] = {
                "total_ec2_instances": len(resources["ec2_instances"]),
                "total_s3_buckets": len(resources["s3_buckets"]),
                "total_rds_databases": len(resources["rds_databases"]),
                "total_vpcs": len(resources["vpcs"]),
                "total_subnets": len(resources["subnets"]),
                "total_security_groups": len(resources["security_groups"]),
                "total_route_tables": len(resources["route_tables"]),
                "total_internet_gateways": len(resources["internet_gateways"]),
                "total_nat_gateways": len(resources["nat_gateways"]),
                "total_iam_users": len(resources["iam_users"]),
                "total_iam_roles": len(resources["iam_roles"]),
                "total_lambda_functions": len(resources["lambda_functions"]),
                "total_sns_topics": len(resources["sns_topics"]),
                "total_sqs_queues": len(resources["sqs_queues"]),
                "total_ecs_clusters": len(resources["ecs_clusters"]),
                "discovered_at": datetime.now(UTC).isoformat()
            }

            logger.info(
                "AWS resource discovery completed",
                extra={
                    "aws_account": aws_account_number,
                    "summary": resources["summary"]
                }
            )

            return resources

        except RoleAssumptionError:
            raise
        except Exception as e:
            logger.error(
                f"AWS resource discovery failed: {str(e)}",
                extra={"aws_account": aws_account_number},
                exc_info=True
            )
            raise ResourceDiscoveryError(
                self.provider_name,
                "multiple",
                str(e)
            )
    
    async def revoke_access(self, account_id: str) -> bool:
        """
        Revoke AWS account access.
        
        This is handled on the customer side by deleting the IAM role.
        We just clean up our database records.
        """
        logger.info(
            "AWS access revocation initiated",
            extra={"account_id": account_id}
        )
        # Implementation would remove database records
        return True
    
    def get_provider_name(self) -> str:
        """Get AWS provider name"""
        return self.provider_name
    
    # ==================== Private Methods ====================
    
    def _generate_cloudformation_template(
        self,
        external_id: str,
        role_name: str = "OnboardingServiceRole"
    ) -> str:
        """Generate CloudFormation template for IAM role"""
        
        your_account_id = settings.AWS_ACCOUNT_ID
        
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"AWS": f"arn:aws:iam::{your_account_id}:root"},
                    "Action": "sts:AssumeRole",
                    "Condition": {
                        "StringEquals": {"sts:ExternalId": external_id}
                    }
                }
            ]
        }
        
        template = {
            "AWSTemplateFormatVersion": "2010-09-09",
            "Description": "IAM Role for Cloud Account Onboarding Service",
            "Parameters": {
                "ExternalId": {
                    "Type": "String",
                    "Description": "External ID for assume role",
                    "Default": external_id
                },
                "RoleName": {
                    "Type": "String",
                    "Description": "IAM Role name",
                    "Default": role_name
                }
            },
            "Resources": {
                "OnboardingRole": {
                    "Type": "AWS::IAM::Role",
                    "Properties": {
                        "RoleName": {"Ref": "RoleName"},
                        "AssumeRolePolicyDocument": trust_policy,
                        "ManagedPolicyArns": [
                            "arn:aws:iam::aws:policy/ReadOnlyAccess"
                        ],
                        "Tags": [
                            {"Key": "Purpose", "Value": "CloudAccountOnboarding"},
                            {"Key": "CreatedBy", "Value": "OnboardingService"}
                        ]
                    }
                }
            },
            "Outputs": {
                "RoleArn": {
                    "Description": "ARN of the onboarding role",
                    "Value": {"Fn::GetAtt": ["OnboardingRole", "Arn"]}
                },
                "RoleName": {
                    "Description": "Name of the role",
                    "Value": {"Ref": "OnboardingRole"}
                }
            }
        }
        
        return json.dumps(template, indent=2)
    
    def _generate_cloudformation_url(self, template: str) -> str:
        """
        Generate CloudFormation quick-create URL.

        - Always uploads template to S3 (creates bucket if needed in development)
        - Uses TemplateURL parameter for AWS Console
        """
        import urllib.parse

        try:
            region = settings.AWS_REGION or "us-east-1"
            bucket_name = settings.CF_TEMPLATE_BUCKET

            # Ensure S3 bucket exists (especially important for development)
            self._ensure_s3_bucket_exists(bucket_name, region)

            # Upload template to S3 (without ACL - using bucket policy instead)
            template_key = f"templates/{uuid.uuid4()}.json"
            self.s3_client.put_object(
                Bucket=bucket_name,
                Key=template_key,
                Body=template,
                ContentType="application/json"
            )

            # Generate S3 URL for the template
            template_url = f"https://{bucket_name}.s3.amazonaws.com/{template_key}"

            # Build CloudFormation quick-create URL with templateURL parameter
            cf_url = (
                f"https://console.aws.amazon.com/cloudformation/home?"
                f"region={region}"
                f"#/stacks/quickcreate?"
                f"stackName=OnboardingServiceRole"
                f"&templateURL={urllib.parse.quote(template_url, safe='')}"
            )

            logger.info(
                "CloudFormation URL generated with S3 template",
                extra={
                    "bucket": bucket_name,
                    "key": template_key,
                    "region": region,
                    "environment": settings.ENVIRONMENT
                }
            )

            return cf_url

        except Exception as e:
            logger.error(
                f"Failed to generate CloudFormation URL: {str(e)}",
                exc_info=True
            )
            raise CloudOnboardingException(
                message=f"Failed to generate CloudFormation URL: {str(e)}",
                error_code="CF_URL_GENERATION_FAILED",
                provider=self.provider_name
            )

    def _ensure_s3_bucket_exists(self, bucket_name: str, region: str) -> None:
        """
        Ensure S3 bucket exists, create if it doesn't.

        Args:
            bucket_name: Name of the S3 bucket
            region: AWS region
        """
        bucket_exists = False
        try:
            # Check if bucket exists
            self.s3_client.head_bucket(Bucket=bucket_name)
            logger.info(f"S3 bucket '{bucket_name}' already exists")
            bucket_exists = True
        except Exception as e:
            # Bucket doesn't exist, create it
            logger.info(f"Creating S3 bucket '{bucket_name}' in region '{region}'")
            try:
                if region == "us-east-1":
                    # us-east-1 doesn't require LocationConstraint
                    self.s3_client.create_bucket(Bucket=bucket_name)
                else:
                    self.s3_client.create_bucket(
                        Bucket=bucket_name,
                        CreateBucketConfiguration={'LocationConstraint': region}
                    )

                # Set bucket policy to allow CloudFormation and public read for templates
                bucket_policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Sid": "AllowCloudFormationRead",
                            "Effect": "Allow",
                            "Principal": {
                                "Service": "cloudformation.amazonaws.com"
                            },
                            "Action": "s3:GetObject",
                            "Resource": f"arn:aws:s3:::{bucket_name}/templates/*"
                        },
                        {
                            "Sid": "AllowPublicReadTemplates",
                            "Effect": "Allow",
                            "Principal": "*",
                            "Action": "s3:GetObject",
                            "Resource": f"arn:aws:s3:::{bucket_name}/templates/*"
                        }
                    ]
                }

                self.s3_client.put_bucket_policy(
                    Bucket=bucket_name,
                    Policy=json.dumps(bucket_policy)
                )

                # Disable Block Public Access for this bucket to allow public read
                self.s3_client.put_public_access_block(
                    Bucket=bucket_name,
                    PublicAccessBlockConfiguration={
                        'BlockPublicAcls': True,  # Still block ACLs
                        'IgnorePublicAcls': True,
                        'BlockPublicPolicy': False,  # Allow public bucket policies
                        'RestrictPublicBuckets': False
                    }
                )

                logger.info(f"S3 bucket '{bucket_name}' created successfully with public read policy")
            except Exception as create_error:
                logger.error(
                    f"Failed to create S3 bucket: {str(create_error)}",
                    exc_info=True
                )
                raise

        # If bucket already existed, ensure it has the correct policy
        if bucket_exists:
            try:
                bucket_policy = {
                    "Version": "2012-10-17",
                    "Statement": [
                        {
                            "Sid": "AllowCloudFormationRead",
                            "Effect": "Allow",
                            "Principal": {
                                "Service": "cloudformation.amazonaws.com"
                            },
                            "Action": "s3:GetObject",
                            "Resource": f"arn:aws:s3:::{bucket_name}/templates/*"
                        },
                        {
                            "Sid": "AllowPublicReadTemplates",
                            "Effect": "Allow",
                            "Principal": "*",
                            "Action": "s3:GetObject",
                            "Resource": f"arn:aws:s3:::{bucket_name}/templates/*"
                        }
                    ]
                }

                self.s3_client.put_bucket_policy(
                    Bucket=bucket_name,
                    Policy=json.dumps(bucket_policy)
                )

                # Update Block Public Access settings
                self.s3_client.put_public_access_block(
                    Bucket=bucket_name,
                    PublicAccessBlockConfiguration={
                        'BlockPublicAcls': True,
                        'IgnorePublicAcls': True,
                        'BlockPublicPolicy': False,
                        'RestrictPublicBuckets': False
                    }
                )

                logger.info(f"Updated bucket policy for '{bucket_name}'")
            except Exception as policy_error:
                logger.warning(
                    f"Failed to update bucket policy (bucket may already have correct settings): {str(policy_error)}"
                )
    
    def _prepare_onboarding_instructions(
        self,
        onboarding_token: str,
        external_id: str
    ) -> str:
        """Prepare onboarding instructions for customer"""
        
        return f"""
AWS Account Onboarding Instructions:

1. Click the CloudFormation link provided
2. Review the template (creates an IAM role with read-only access)
3. Click "Create Stack"
4. Wait for stack creation (2-3 minutes)
5. Retrieve the Role ARN from CloudFormation outputs
6. Return to our portal and verify your account

Your onboarding token: {onboarding_token}
External ID: {external_id}

Once verified, your AWS resources will be automatically discovered.
        """.strip()
    
    def _assume_customer_role(
        self,
        customer_account_number: str,
        role_name: str,
        external_id: Optional[str] = None,
        session_name: str = "OnboardingService"
    ) -> Dict[str, str]:
        """Assume IAM role in customer's AWS account"""
        
        role_arn = f"arn:aws:iam::{customer_account_number}:role/{role_name}"
        
        logger.info(
            "Assuming customer role",
            extra={
                "account": customer_account_number,
                "role": role_name
            }
        )
        
        try:
            assume_role_params = {
                "RoleArn": role_arn,
                "RoleSessionName": session_name,
                "DurationSeconds": 3600
            }
            
            if external_id:
                assume_role_params["ExternalId"] = external_id
            
            response = self.sts_client.assume_role(**assume_role_params)
            credentials = response["Credentials"]
            
            logger.info(
                "Successfully assumed customer role",
                extra={
                    "account": customer_account_number,
                    "expires_at": credentials["Expiration"].isoformat()
                }
            )
            
            return {
                "access_key": credentials["AccessKeyId"],
                "secret_key": credentials["SecretAccessKey"],
                "session_token": credentials["SessionToken"],
                "expires_at": credentials["Expiration"].isoformat(),
                "role_arn": role_arn
            }
        
        except Exception as e:
            logger.error(
                f"Failed to assume role: {str(e)}",
                extra={"account": customer_account_number},
                exc_info=True
            )
            raise RoleAssumptionError(customer_account_number, role_arn, str(e))
    
    def _discover_ec2_instances(
        self,
        ec2_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover EC2 instances with full configuration details"""

        try:
            response = ec2_client.describe_instances()
            for reservation in response.get("Reservations", []):
                for instance in reservation.get("Instances", []):
                    # Extract tags as key-value dict
                    tags = {tag["Key"]: tag["Value"] for tag in instance.get("Tags", [])}

                    # Get instance name from tags
                    instance_name = tags.get("Name", instance["InstanceId"])

                    # Build comprehensive instance data
                    instance_data = {
                        # Basic Info
                        "instance_id": instance["InstanceId"],
                        "instance_name": instance_name,
                        "instance_type": instance["InstanceType"],
                        "state": instance["State"]["Name"],
                        "state_reason": instance.get("StateReason", {}).get("Message"),

                        # Location
                        "region": instance["Placement"]["AvailabilityZone"][:-1],  # Remove AZ letter
                        "availability_zone": instance["Placement"]["AvailabilityZone"],
                        "placement_group": instance.get("Placement", {}).get("GroupName"),
                        "tenancy": instance.get("Placement", {}).get("Tenancy"),

                        # Network
                        "private_ip": instance.get("PrivateIpAddress"),
                        "public_ip": instance.get("PublicIpAddress"),
                        "private_dns": instance.get("PrivateDnsName"),
                        "public_dns": instance.get("PublicDnsName"),
                        "vpc_id": instance.get("VpcId"),
                        "subnet_id": instance.get("SubnetId"),

                        # Security
                        "security_groups": [
                            {"id": sg["GroupId"], "name": sg["GroupName"]}
                            for sg in instance.get("SecurityGroups", [])
                        ],
                        "iam_instance_profile": instance.get("IamInstanceProfile", {}).get("Arn"),
                        "key_name": instance.get("KeyName"),

                        # AMI & Platform
                        "image_id": instance.get("ImageId"),
                        "platform": instance.get("Platform", "linux"),
                        "platform_details": instance.get("PlatformDetails"),
                        "architecture": instance.get("Architecture"),
                        "virtualization_type": instance.get("VirtualizationType"),
                        "hypervisor": instance.get("Hypervisor"),

                        # Storage
                        "root_device_name": instance.get("RootDeviceName"),
                        "root_device_type": instance.get("RootDeviceType"),
                        "block_device_mappings": [
                            {
                                "device_name": bdm.get("DeviceName"),
                                "volume_id": bdm.get("Ebs", {}).get("VolumeId"),
                                "status": bdm.get("Ebs", {}).get("Status"),
                                "delete_on_termination": bdm.get("Ebs", {}).get("DeleteOnTermination")
                            }
                            for bdm in instance.get("BlockDeviceMappings", [])
                        ],

                        # Network Interfaces
                        "network_interfaces": [
                            {
                                "id": ni.get("NetworkInterfaceId"),
                                "private_ip": ni.get("PrivateIpAddress"),
                                "public_ip": ni.get("Association", {}).get("PublicIp"),
                                "subnet_id": ni.get("SubnetId"),
                                "vpc_id": ni.get("VpcId"),
                                "source_dest_check": ni.get("SourceDestCheck")
                            }
                            for ni in instance.get("NetworkInterfaces", [])
                        ],

                        # Monitoring & Lifecycle
                        "monitoring_state": instance.get("Monitoring", {}).get("State"),
                        "launch_time": instance["LaunchTime"].isoformat(),
                        "lifecycle": instance.get("InstanceLifecycle"),  # spot, scheduled, etc.
                        "spot_instance_request_id": instance.get("SpotInstanceRequestId"),

                        # CPU & Performance
                        "cpu_options": {
                            "core_count": instance.get("CpuOptions", {}).get("CoreCount"),
                            "threads_per_core": instance.get("CpuOptions", {}).get("ThreadsPerCore")
                        },
                        "ebs_optimized": instance.get("EbsOptimized"),
                        "ena_support": instance.get("EnaSupport"),

                        # Metadata & Settings
                        "source_dest_check": instance.get("SourceDestCheck"),
                        "sriov_net_support": instance.get("SriovNetSupport"),
                        "hibernation_options": instance.get("HibernationOptions", {}).get("Configured"),
                        "metadata_options": {
                            "http_tokens": instance.get("MetadataOptions", {}).get("HttpTokens"),
                            "http_put_response_hop_limit": instance.get("MetadataOptions", {}).get("HttpPutResponseHopLimit"),
                            "http_endpoint": instance.get("MetadataOptions", {}).get("HttpEndpoint")
                        },

                        # Tags
                        "tags": tags
                    }

                    resources["ec2_instances"].append(instance_data)

            logger.info(
                f"Found {len(resources['ec2_instances'])} EC2 instances with full details",
                extra={"account": account_id}
            )
        except Exception as e:
            logger.warning(
                f"Failed to discover EC2: {str(e)}",
                extra={"account": account_id}
            )
    
    def _discover_s3_buckets(
        self,
        s3_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover S3 buckets with full configuration details"""

        try:
            response = s3_client.list_buckets()
            for bucket in response.get("Buckets", []):
                bucket_name = bucket["Name"]

                # Get bucket location
                region = "us-east-1"
                try:
                    location_response = s3_client.get_bucket_location(Bucket=bucket_name)
                    region = location_response.get("LocationConstraint") or "us-east-1"
                except Exception:
                    pass

                # Get bucket tags
                tags = {}
                try:
                    tags_response = s3_client.get_bucket_tagging(Bucket=bucket_name)
                    tags = {tag["Key"]: tag["Value"] for tag in tags_response.get("TagSet", [])}
                except Exception:
                    pass

                # Get versioning status
                versioning_enabled = False
                try:
                    versioning_response = s3_client.get_bucket_versioning(Bucket=bucket_name)
                    versioning_enabled = versioning_response.get("Status") == "Enabled"
                except Exception:
                    pass

                # Get encryption configuration
                encryption_enabled = False
                encryption_rules = []
                try:
                    encryption_response = s3_client.get_bucket_encryption(Bucket=bucket_name)
                    encryption_enabled = True
                    encryption_rules = encryption_response.get("ServerSideEncryptionConfiguration", {}).get("Rules", [])
                except Exception:
                    pass

                # Get public access block configuration
                block_public_acls = False
                ignore_public_acls = False
                block_public_policy = False
                restrict_public_buckets = False
                try:
                    public_access_response = s3_client.get_public_access_block(Bucket=bucket_name)
                    config = public_access_response.get("PublicAccessBlockConfiguration", {})
                    block_public_acls = config.get("BlockPublicAcls", False)
                    ignore_public_acls = config.get("IgnorePublicAcls", False)
                    block_public_policy = config.get("BlockPublicPolicy", False)
                    restrict_public_buckets = config.get("RestrictPublicBuckets", False)
                except Exception:
                    pass

                # Get logging configuration
                logging_enabled = False
                logging_target_bucket = None
                try:
                    logging_response = s3_client.get_bucket_logging(Bucket=bucket_name)
                    if "LoggingEnabled" in logging_response:
                        logging_enabled = True
                        logging_target_bucket = logging_response["LoggingEnabled"].get("TargetBucket")
                except Exception:
                    pass

                # Get lifecycle configuration
                lifecycle_rules = []
                try:
                    lifecycle_response = s3_client.get_bucket_lifecycle_configuration(Bucket=bucket_name)
                    lifecycle_rules = lifecycle_response.get("Rules", [])
                except Exception:
                    pass

                # Get replication configuration
                replication_enabled = False
                replication_rules = []
                try:
                    replication_response = s3_client.get_bucket_replication(Bucket=bucket_name)
                    replication_enabled = True
                    replication_rules = replication_response.get("ReplicationConfiguration", {}).get("Rules", [])
                except Exception:
                    pass

                # Get website configuration
                website_enabled = False
                website_endpoint = None
                try:
                    website_response = s3_client.get_bucket_website(Bucket=bucket_name)
                    website_enabled = True
                    website_endpoint = f"{bucket_name}.s3-website-{region}.amazonaws.com"
                except Exception:
                    pass

                # Get ACL (Access Control List)
                acl_grants = []
                try:
                    acl_response = s3_client.get_bucket_acl(Bucket=bucket_name)
                    acl_grants = [
                        {
                            "grantee": grant.get("Grantee", {}).get("DisplayName") or grant.get("Grantee", {}).get("URI"),
                            "permission": grant.get("Permission")
                        }
                        for grant in acl_response.get("Grants", [])
                    ]
                except Exception:
                    pass

                # Build comprehensive bucket data
                bucket_data = {
                    # Basic Info
                    "name": bucket_name,
                    "creation_date": bucket["CreationDate"].isoformat(),
                    "region": region,

                    # Security & Access
                    "encryption_enabled": encryption_enabled,
                    "encryption_rules": encryption_rules,
                    "versioning_enabled": versioning_enabled,
                    "block_public_acls": block_public_acls,
                    "ignore_public_acls": ignore_public_acls,
                    "block_public_policy": block_public_policy,
                    "restrict_public_buckets": restrict_public_buckets,
                    "public_access_blocked": (
                        block_public_acls and
                        ignore_public_acls and
                        block_public_policy and
                        restrict_public_buckets
                    ),

                    # Logging & Monitoring
                    "logging_enabled": logging_enabled,
                    "logging_target_bucket": logging_target_bucket,

                    # Lifecycle & Replication
                    "lifecycle_rules_count": len(lifecycle_rules),
                    "lifecycle_rules": lifecycle_rules,
                    "replication_enabled": replication_enabled,
                    "replication_rules_count": len(replication_rules),

                    # Website Hosting
                    "website_enabled": website_enabled,
                    "website_endpoint": website_endpoint,

                    # ACL
                    "acl_grants": acl_grants,

                    # Tags
                    "tags": tags
                }

                resources["s3_buckets"].append(bucket_data)

            logger.info(
                f"Found {len(resources['s3_buckets'])} S3 buckets with full details",
                extra={"account": account_id}
            )
        except Exception as e:
            logger.warning(
                f"Failed to discover S3: {str(e)}",
                extra={"account": account_id}
            )
    
    def _discover_rds_databases(
        self,
        rds_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover RDS databases with full configuration details"""

        try:
            response = rds_client.describe_db_instances()
            for db in response.get("DBInstances", []):
                # Extract tags
                tags = {tag["Key"]: tag["Value"] for tag in db.get("TagList", [])}

                # Build comprehensive RDS data
                db_data = {
                    # Basic Info
                    "db_instance_identifier": db["DBInstanceIdentifier"],
                    "db_name": db.get("DBName"),
                    "engine": db["Engine"],
                    "engine_version": db["EngineVersion"],
                    "status": db["DBInstanceStatus"],

                    # Instance Configuration
                    "db_instance_class": db["DBInstanceClass"],
                    "allocated_storage": db.get("AllocatedStorage"),
                    "storage_type": db.get("StorageType"),
                    "iops": db.get("Iops"),
                    "storage_encrypted": db.get("StorageEncrypted", False),
                    "kms_key_id": db.get("KmsKeyId"),

                    # Network & Connectivity
                    "endpoint": db.get("Endpoint", {}).get("Address"),
                    "port": db.get("Endpoint", {}).get("Port"),
                    "publicly_accessible": db.get("PubliclyAccessible", False),
                    "availability_zone": db.get("AvailabilityZone"),
                    "multi_az": db.get("MultiAZ", False),
                    "secondary_availability_zone": db.get("SecondaryAvailabilityZone"),

                    # VPC & Security
                    "vpc_id": db.get("DBSubnetGroup", {}).get("VpcId"),
                    "db_subnet_group": db.get("DBSubnetGroup", {}).get("DBSubnetGroupName"),
                    "vpc_security_groups": [
                        {
                            "id": sg.get("VpcSecurityGroupId"),
                            "status": sg.get("Status")
                        }
                        for sg in db.get("VpcSecurityGroups", [])
                    ],

                    # Parameter & Option Groups
                    "db_parameter_groups": [
                        {
                            "name": pg.get("DBParameterGroupName"),
                            "status": pg.get("ParameterApplyStatus")
                        }
                        for pg in db.get("DBParameterGroups", [])
                    ],
                    "option_group_memberships": [
                        {
                            "name": og.get("OptionGroupName"),
                            "status": og.get("Status")
                        }
                        for og in db.get("OptionGroupMemberships", [])
                    ],

                    # Backup & Maintenance
                    "backup_retention_period": db.get("BackupRetentionPeriod"),
                    "preferred_backup_window": db.get("PreferredBackupWindow"),
                    "preferred_maintenance_window": db.get("PreferredMaintenanceWindow"),
                    "latest_restorable_time": db.get("LatestRestorableTime").isoformat() if db.get("LatestRestorableTime") else None,
                    "auto_minor_version_upgrade": db.get("AutoMinorVersionUpgrade", False),
                    "copy_tags_to_snapshot": db.get("CopyTagsToSnapshot", False),

                    # Monitoring & Performance
                    "enhanced_monitoring_resource_arn": db.get("EnhancedMonitoringResourceArn"),
                    "monitoring_interval": db.get("MonitoringInterval"),
                    "monitoring_role_arn": db.get("MonitoringRoleArn"),
                    "performance_insights_enabled": db.get("PerformanceInsightsEnabled", False),
                    "performance_insights_kms_key_id": db.get("PerformanceInsightsKMSKeyId"),
                    "performance_insights_retention_period": db.get("PerformanceInsightsRetentionPeriod"),

                    # Read Replicas
                    "read_replica_source_db_instance_identifier": db.get("ReadReplicaSourceDBInstanceIdentifier"),
                    "read_replica_db_instance_identifiers": db.get("ReadReplicaDBInstanceIdentifiers", []),

                    # License & Character Set
                    "license_model": db.get("LicenseModel"),
                    "character_set_name": db.get("CharacterSetName"),

                    # IAM Authentication
                    "iam_database_authentication_enabled": db.get("IAMDatabaseAuthenticationEnabled", False),

                    # Deletion Protection
                    "deletion_protection": db.get("DeletionProtection", False),

                    # CloudWatch Logs
                    "enabled_cloudwatch_logs_exports": db.get("EnabledCloudwatchLogsExports", []),

                    # Associated Roles
                    "associated_roles": [
                        {
                            "role_arn": role.get("RoleArn"),
                            "feature_name": role.get("FeatureName"),
                            "status": role.get("Status")
                        }
                        for role in db.get("AssociatedRoles", [])
                    ],

                    # Instance Creation Time
                    "instance_create_time": db.get("InstanceCreateTime").isoformat() if db.get("InstanceCreateTime") else None,

                    # Master Username
                    "master_username": db.get("MasterUsername"),

                    # CA Certificate
                    "ca_certificate_identifier": db.get("CACertificateIdentifier"),

                    # Domain Membership (Active Directory)
                    "domain_memberships": [
                        {
                            "domain": dm.get("Domain"),
                            "status": dm.get("Status"),
                            "fqdn": dm.get("FQDN"),
                            "iam_role_name": dm.get("IAMRoleName")
                        }
                        for dm in db.get("DomainMemberships", [])
                    ],

                    # Tags
                    "tags": tags
                }

                resources["rds_databases"].append(db_data)

            logger.info(
                f"Found {len(resources['rds_databases'])} RDS databases with full details",
                extra={"account": account_id}
            )
        except Exception as e:
            logger.warning(
                f"Failed to discover RDS: {str(e)}",
                extra={"account": account_id}
            )
    
    def _discover_vpcs(
        self,
        ec2_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover VPCs with full configuration details"""

        try:
            response = ec2_client.describe_vpcs()
            for vpc in response.get("Vpcs", []):
                # Extract tags
                tags = {tag["Key"]: tag["Value"] for tag in vpc.get("Tags", [])}
                vpc_name = tags.get("Name", vpc["VpcId"])

                # Build comprehensive VPC data
                vpc_data = {
                    # Basic Info
                    "vpc_id": vpc["VpcId"],
                    "vpc_name": vpc_name,
                    "state": vpc["State"],
                    "cidr_block": vpc["CidrBlock"],
                    "cidr_block_association_set": [
                        {
                            "cidr_block": assoc.get("CidrBlock"),
                            "association_id": assoc.get("AssociationId"),
                            "state": assoc.get("CidrBlockState", {}).get("State")
                        }
                        for assoc in vpc.get("CidrBlockAssociationSet", [])
                    ],

                    # IPv6
                    "ipv6_cidr_block_association_set": [
                        {
                            "ipv6_cidr_block": assoc.get("Ipv6CidrBlock"),
                            "association_id": assoc.get("AssociationId"),
                            "state": assoc.get("Ipv6CidrBlockState", {}).get("State")
                        }
                        for assoc in vpc.get("Ipv6CidrBlockAssociationSet", [])
                    ],

                    # DHCP Options
                    "dhcp_options_id": vpc.get("DhcpOptionsId"),

                    # Tenancy
                    "instance_tenancy": vpc.get("InstanceTenancy"),

                    # DNS Settings
                    "is_default": vpc.get("IsDefault", False),
                    "enable_dns_support": None,  # Will be populated below
                    "enable_dns_hostnames": None,  # Will be populated below

                    # Owner
                    "owner_id": vpc.get("OwnerId"),

                    # Tags
                    "tags": tags
                }

                # Get DNS attributes (requires separate API call)
                try:
                    dns_support_response = ec2_client.describe_vpc_attribute(
                        VpcId=vpc["VpcId"],
                        Attribute="enableDnsSupport"
                    )
                    vpc_data["enable_dns_support"] = dns_support_response.get("EnableDnsSupport", {}).get("Value", False)
                except Exception:
                    pass

                try:
                    dns_hostnames_response = ec2_client.describe_vpc_attribute(
                        VpcId=vpc["VpcId"],
                        Attribute="enableDnsHostnames"
                    )
                    vpc_data["enable_dns_hostnames"] = dns_hostnames_response.get("EnableDnsHostnames", {}).get("Value", False)
                except Exception:
                    pass

                resources["vpcs"].append(vpc_data)

            logger.info(
                f"Found {len(resources['vpcs'])} VPCs with full details",
                extra={"account": account_id}
            )
        except Exception as e:
            logger.warning(
                f"Failed to discover VPCs: {str(e)}",
                extra={"account": account_id}
            )

    def _discover_subnets(
        self,
        ec2_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover Subnets with full configuration details"""

        try:
            response = ec2_client.describe_subnets()
            for subnet in response.get("Subnets", []):
                tags = {tag["Key"]: tag["Value"] for tag in subnet.get("Tags", [])}
                subnet_name = tags.get("Name", subnet["SubnetId"])

                subnet_data = {
                    "subnet_id": subnet["SubnetId"],
                    "subnet_name": subnet_name,
                    "vpc_id": subnet["VpcId"],
                    "availability_zone": subnet["AvailabilityZone"],
                    "availability_zone_id": subnet.get("AvailabilityZoneId"),
                    "cidr_block": subnet["CidrBlock"],
                    "ipv6_cidr_block_association_set": [
                        {"ipv6_cidr_block": assoc.get("Ipv6CidrBlock"), "state": assoc.get("Ipv6CidrBlockState", {}).get("State")}
                        for assoc in subnet.get("Ipv6CidrBlockAssociationSet", [])
                    ],
                    "state": subnet["State"],
                    "available_ip_address_count": subnet.get("AvailableIpAddressCount"),
                    "map_public_ip_on_launch": subnet.get("MapPublicIpOnLaunch", False),
                    "assign_ipv6_address_on_creation": subnet.get("AssignIpv6AddressOnCreation", False),
                    "default_for_az": subnet.get("DefaultForAz", False),
                    "owner_id": subnet.get("OwnerId"),
                    "tags": tags
                }
                resources["subnets"].append(subnet_data)

            logger.info(f"Found {len(resources['subnets'])} subnets", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover subnets: {str(e)}", extra={"account": account_id})

    def _discover_security_groups(
        self,
        ec2_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover Security Groups with full rules"""

        try:
            response = ec2_client.describe_security_groups()
            for sg in response.get("SecurityGroups", []):
                tags = {tag["Key"]: tag["Value"] for tag in sg.get("Tags", [])}

                sg_data = {
                    "group_id": sg["GroupId"],
                    "group_name": sg["GroupName"],
                    "description": sg.get("Description"),
                    "vpc_id": sg.get("VpcId"),
                    "owner_id": sg.get("OwnerId"),
                    "ingress_rules": [
                        {
                            "ip_protocol": rule.get("IpProtocol"),
                            "from_port": rule.get("FromPort"),
                            "to_port": rule.get("ToPort"),
                            "ip_ranges": [r.get("CidrIp") for r in rule.get("IpRanges", [])],
                            "ipv6_ranges": [r.get("CidrIpv6") for r in rule.get("Ipv6Ranges", [])],
                            "user_id_group_pairs": [{"group_id": p.get("GroupId"), "description": p.get("Description")} for p in rule.get("UserIdGroupPairs", [])]
                        }
                        for rule in sg.get("IpPermissions", [])
                    ],
                    "egress_rules": [
                        {
                            "ip_protocol": rule.get("IpProtocol"),
                            "from_port": rule.get("FromPort"),
                            "to_port": rule.get("ToPort"),
                            "ip_ranges": [r.get("CidrIp") for r in rule.get("IpRanges", [])],
                            "ipv6_ranges": [r.get("CidrIpv6") for r in rule.get("Ipv6Ranges", [])],
                            "user_id_group_pairs": [{"group_id": p.get("GroupId"), "description": p.get("Description")} for p in rule.get("UserIdGroupPairs", [])]
                        }
                        for rule in sg.get("IpPermissionsEgress", [])
                    ],
                    "tags": tags
                }
                resources["security_groups"].append(sg_data)

            logger.info(f"Found {len(resources['security_groups'])} security groups", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover security groups: {str(e)}", extra={"account": account_id})

    def _discover_route_tables(
        self,
        ec2_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover Route Tables with routes"""

        try:
            response = ec2_client.describe_route_tables()
            for rt in response.get("RouteTables", []):
                tags = {tag["Key"]: tag["Value"] for tag in rt.get("Tags", [])}

                rt_data = {
                    "route_table_id": rt["RouteTableId"],
                    "vpc_id": rt["VpcId"],
                    "owner_id": rt.get("OwnerId"),
                    "routes": [
                        {
                            "destination_cidr_block": route.get("DestinationCidrBlock"),
                            "destination_ipv6_cidr_block": route.get("DestinationIpv6CidrBlock"),
                            "gateway_id": route.get("GatewayId"),
                            "nat_gateway_id": route.get("NatGatewayId"),
                            "instance_id": route.get("InstanceId"),
                            "vpc_peering_connection_id": route.get("VpcPeeringConnectionId"),
                            "network_interface_id": route.get("NetworkInterfaceId"),
                            "state": route.get("State"),
                            "origin": route.get("Origin")
                        }
                        for route in rt.get("Routes", [])
                    ],
                    "associations": [
                        {"subnet_id": assoc.get("SubnetId"), "main": assoc.get("Main", False), "association_id": assoc.get("RouteTableAssociationId")}
                        for assoc in rt.get("Associations", [])
                    ],
                    "tags": tags
                }
                resources["route_tables"].append(rt_data)

            logger.info(f"Found {len(resources['route_tables'])} route tables", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover route tables: {str(e)}", extra={"account": account_id})

    def _discover_internet_gateways(
        self,
        ec2_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover Internet Gateways"""

        try:
            response = ec2_client.describe_internet_gateways()
            for igw in response.get("InternetGateways", []):
                tags = {tag["Key"]: tag["Value"] for tag in igw.get("Tags", [])}

                igw_data = {
                    "internet_gateway_id": igw["InternetGatewayId"],
                    "attachments": [{"vpc_id": att.get("VpcId"), "state": att.get("State")} for att in igw.get("Attachments", [])],
                    "owner_id": igw.get("OwnerId"),
                    "tags": tags
                }
                resources["internet_gateways"].append(igw_data)

            logger.info(f"Found {len(resources['internet_gateways'])} internet gateways", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover internet gateways: {str(e)}", extra={"account": account_id})

    def _discover_nat_gateways(
        self,
        ec2_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover NAT Gateways"""

        try:
            response = ec2_client.describe_nat_gateways()
            for nat in response.get("NatGateways", []):
                tags = {tag["Key"]: tag["Value"] for tag in nat.get("Tags", [])}

                nat_data = {
                    "nat_gateway_id": nat["NatGatewayId"],
                    "vpc_id": nat.get("VpcId"),
                    "subnet_id": nat.get("SubnetId"),
                    "state": nat.get("State"),
                    "connectivity_type": nat.get("ConnectivityType"),
                    "nat_gateway_addresses": [
                        {"allocation_id": addr.get("AllocationId"), "public_ip": addr.get("PublicIp"), "private_ip": addr.get("PrivateIp")}
                        for addr in nat.get("NatGatewayAddresses", [])
                    ],
                    "create_time": nat.get("CreateTime").isoformat() if nat.get("CreateTime") else None,
                    "tags": tags
                }
                resources["nat_gateways"].append(nat_data)

            logger.info(f"Found {len(resources['nat_gateways'])} NAT gateways", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover NAT gateways: {str(e)}", extra={"account": account_id})

    def _discover_iam_users(
        self,
        iam_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover IAM Users"""

        try:
            response = iam_client.list_users()
            for user in response.get("Users", []):
                # Get user tags
                tags = {}
                try:
                    tags_response = iam_client.list_user_tags(UserName=user["UserName"])
                    tags = {tag["Key"]: tag["Value"] for tag in tags_response.get("Tags", [])}
                except Exception:
                    pass

                # Get attached policies
                attached_policies = []
                try:
                    pol_response = iam_client.list_attached_user_policies(UserName=user["UserName"])
                    attached_policies = [{"policy_name": p["PolicyName"], "policy_arn": p["PolicyArn"]} for p in pol_response.get("AttachedPolicies", [])]
                except Exception:
                    pass

                user_data = {
                    "user_name": user["UserName"],
                    "user_id": user["UserId"],
                    "arn": user["Arn"],
                    "create_date": user.get("CreateDate").isoformat() if user.get("CreateDate") else None,
                    "password_last_used": user.get("PasswordLastUsed").isoformat() if user.get("PasswordLastUsed") else None,
                    "path": user.get("Path"),
                    "attached_policies": attached_policies,
                    "tags": tags
                }
                resources["iam_users"].append(user_data)

            logger.info(f"Found {len(resources['iam_users'])} IAM users", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover IAM users: {str(e)}", extra={"account": account_id})

    def _discover_iam_roles(
        self,
        iam_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover IAM Roles"""

        try:
            response = iam_client.list_roles()
            for role in response.get("Roles", []):
                # Get role tags
                tags = {}
                try:
                    tags_response = iam_client.list_role_tags(RoleName=role["RoleName"])
                    tags = {tag["Key"]: tag["Value"] for tag in tags_response.get("Tags", [])}
                except Exception:
                    pass

                # Get attached policies
                attached_policies = []
                try:
                    pol_response = iam_client.list_attached_role_policies(RoleName=role["RoleName"])
                    attached_policies = [{"policy_name": p["PolicyName"], "policy_arn": p["PolicyArn"]} for p in pol_response.get("AttachedPolicies", [])]
                except Exception:
                    pass

                role_data = {
                    "role_name": role["RoleName"],
                    "role_id": role["RoleId"],
                    "arn": role["Arn"],
                    "create_date": role.get("CreateDate").isoformat() if role.get("CreateDate") else None,
                    "path": role.get("Path"),
                    "description": role.get("Description"),
                    "max_session_duration": role.get("MaxSessionDuration"),
                    "assume_role_policy_document": role.get("AssumeRolePolicyDocument"),
                    "attached_policies": attached_policies,
                    "tags": tags
                }
                resources["iam_roles"].append(role_data)

            logger.info(f"Found {len(resources['iam_roles'])} IAM roles", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover IAM roles: {str(e)}", extra={"account": account_id})

    def _discover_lambda_functions(
        self,
        lambda_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover Lambda Functions"""

        try:
            response = lambda_client.list_functions()
            for func in response.get("Functions", []):
                # Get function tags
                tags = {}
                try:
                    tags_response = lambda_client.list_tags(Resource=func["FunctionArn"])
                    tags = tags_response.get("Tags", {})
                except Exception:
                    pass

                func_data = {
                    "function_name": func["FunctionName"],
                    "function_arn": func["FunctionArn"],
                    "runtime": func.get("Runtime"),
                    "role": func.get("Role"),
                    "handler": func.get("Handler"),
                    "code_size": func.get("CodeSize"),
                    "description": func.get("Description"),
                    "timeout": func.get("Timeout"),
                    "memory_size": func.get("MemorySize"),
                    "last_modified": func.get("LastModified"),
                    "code_sha256": func.get("CodeSha256"),
                    "version": func.get("Version"),
                    "vpc_config": {
                        "subnet_ids": func.get("VpcConfig", {}).get("SubnetIds", []),
                        "security_group_ids": func.get("VpcConfig", {}).get("SecurityGroupIds", []),
                        "vpc_id": func.get("VpcConfig", {}).get("VpcId")
                    },
                    "environment_variables": func.get("Environment", {}).get("Variables", {}),
                    "kms_key_arn": func.get("KMSKeyArn"),
                    "tracing_config": func.get("TracingConfig", {}).get("Mode"),
                    "layers": [{"arn": layer["Arn"], "code_size": layer.get("CodeSize")} for layer in func.get("Layers", [])],
                    "architectures": func.get("Architectures", []),
                    "tags": tags
                }
                resources["lambda_functions"].append(func_data)

            logger.info(f"Found {len(resources['lambda_functions'])} Lambda functions", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover Lambda functions: {str(e)}", extra={"account": account_id})

    def _discover_sns_topics(
        self,
        sns_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover SNS Topics"""

        try:
            response = sns_client.list_topics()
            for topic in response.get("Topics", []):
                topic_arn = topic["TopicArn"]

                # Get topic attributes
                attributes = {}
                try:
                    attr_response = sns_client.get_topic_attributes(TopicArn=topic_arn)
                    attributes = attr_response.get("Attributes", {})
                except Exception:
                    pass

                # Get topic tags
                tags = {}
                try:
                    tags_response = sns_client.list_tags_for_resource(ResourceArn=topic_arn)
                    tags = {tag["Key"]: tag["Value"] for tag in tags_response.get("Tags", [])}
                except Exception:
                    pass

                topic_data = {
                    "topic_arn": topic_arn,
                    "topic_name": topic_arn.split(":")[-1],
                    "display_name": attributes.get("DisplayName"),
                    "subscriptions_confirmed": attributes.get("SubscriptionsConfirmed"),
                    "subscriptions_pending": attributes.get("SubscriptionsPending"),
                    "subscriptions_deleted": attributes.get("SubscriptionsDeleted"),
                    "delivery_policy": attributes.get("DeliveryPolicy"),
                    "effective_delivery_policy": attributes.get("EffectiveDeliveryPolicy"),
                    "owner": attributes.get("Owner"),
                    "kms_master_key_id": attributes.get("KmsMasterKeyId"),
                    "tags": tags
                }
                resources["sns_topics"].append(topic_data)

            logger.info(f"Found {len(resources['sns_topics'])} SNS topics", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover SNS topics: {str(e)}", extra={"account": account_id})

    def _discover_sqs_queues(
        self,
        sqs_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover SQS Queues"""

        try:
            response = sqs_client.list_queues()
            for queue_url in response.get("QueueUrls", []):
                # Get queue attributes
                attributes = {}
                try:
                    attr_response = sqs_client.get_queue_attributes(QueueUrl=queue_url, AttributeNames=["All"])
                    attributes = attr_response.get("Attributes", {})
                except Exception:
                    pass

                # Get queue tags
                tags = {}
                try:
                    tags_response = sqs_client.list_queue_tags(QueueUrl=queue_url)
                    tags = tags_response.get("Tags", {})
                except Exception:
                    pass

                queue_data = {
                    "queue_url": queue_url,
                    "queue_name": queue_url.split("/")[-1],
                    "queue_arn": attributes.get("QueueArn"),
                    "approximate_number_of_messages": attributes.get("ApproximateNumberOfMessages"),
                    "approximate_number_of_messages_not_visible": attributes.get("ApproximateNumberOfMessagesNotVisible"),
                    "approximate_number_of_messages_delayed": attributes.get("ApproximateNumberOfMessagesDelayed"),
                    "created_timestamp": attributes.get("CreatedTimestamp"),
                    "last_modified_timestamp": attributes.get("LastModifiedTimestamp"),
                    "visibility_timeout": attributes.get("VisibilityTimeout"),
                    "maximum_message_size": attributes.get("MaximumMessageSize"),
                    "message_retention_period": attributes.get("MessageRetentionPeriod"),
                    "delay_seconds": attributes.get("DelaySeconds"),
                    "receive_message_wait_time_seconds": attributes.get("ReceiveMessageWaitTimeSeconds"),
                    "fifo_queue": attributes.get("FifoQueue") == "true",
                    "content_based_deduplication": attributes.get("ContentBasedDeduplication") == "true",
                    "kms_master_key_id": attributes.get("KmsMasterKeyId"),
                    "kms_data_key_reuse_period_seconds": attributes.get("KmsDataKeyReusePeriodSeconds"),
                    "tags": tags
                }
                resources["sqs_queues"].append(queue_data)

            logger.info(f"Found {len(resources['sqs_queues'])} SQS queues", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover SQS queues: {str(e)}", extra={"account": account_id})

    def _discover_ecs_clusters(
        self,
        ecs_client,
        resources: Dict,
        account_id: str
    ) -> None:
        """Discover ECS Clusters"""

        try:
            response = ecs_client.list_clusters()
            cluster_arns = response.get("clusterArns", [])

            if cluster_arns:
                # Get cluster details
                clusters_response = ecs_client.describe_clusters(clusters=cluster_arns, include=["TAGS", "SETTINGS", "STATISTICS"])
                for cluster in clusters_response.get("clusters", []):
                    tags = {tag["key"]: tag["value"] for tag in cluster.get("tags", [])}

                    cluster_data = {
                        "cluster_name": cluster["clusterName"],
                        "cluster_arn": cluster["clusterArn"],
                        "status": cluster.get("status"),
                        "registered_container_instances_count": cluster.get("registeredContainerInstancesCount"),
                        "running_tasks_count": cluster.get("runningTasksCount"),
                        "pending_tasks_count": cluster.get("pendingTasksCount"),
                        "active_services_count": cluster.get("activeServicesCount"),
                        "statistics": cluster.get("statistics", []),
                        "settings": [{"name": s.get("name"), "value": s.get("value")} for s in cluster.get("settings", [])],
                        "capacity_providers": cluster.get("capacityProviders", []),
                        "default_capacity_provider_strategy": cluster.get("defaultCapacityProviderStrategy", []),
                        "tags": tags
                    }
                    resources["ecs_clusters"].append(cluster_data)

            logger.info(f"Found {len(resources['ecs_clusters'])} ECS clusters", extra={"account": account_id})
        except Exception as e:
            logger.warning(f"Failed to discover ECS clusters: {str(e)}", extra={"account": account_id})
