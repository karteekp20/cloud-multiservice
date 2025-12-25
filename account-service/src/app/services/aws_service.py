"""AWS Integration Service"""

import json
import boto3
import base64
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, UTC
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class AwsService:
    """AWS account onboarding and resource discovery"""
    
    def __init__(self):
        region = settings.AWS_REGION or 'us-east-1'
        self.sts_client = boto3.client('sts', region_name=region)
        self.ec2_client = boto3.client('ec2', region_name=region)
        self.s3_client = boto3.client('s3', region_name=region)
        self.rds_client = boto3.client('rds', region_name=region)
        self.iam_client = boto3.client('iam', region_name=region)
    
    def generate_cloudformation_template(
        self,
        external_id: Optional[str] = None,
        role_name: str = "OnboardingServiceRole"
    ) -> str:
        """
        Generate CloudFormation template for customer to deploy
        
        This creates an IAM role that trusts your AWS account
        """
        
        # Our AWS account ID (should be in config)
        your_account_id = settings.AWS_ACCOUNT_ID
        
        trust_policy = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {
                        "AWS": f"arn:aws:iam::{your_account_id}:root"
                    },
                    "Action": "sts:AssumeRole",
                    "Condition": {}
                }
            ]
        }
        
        # Add external ID if provided (recommended for security)
        if external_id:
            trust_policy["Statement"][0]["Condition"] = {
                "StringEquals": {
                    "sts:ExternalId": external_id
                }
            }
        
        # CloudFormation template
        template = {
            "AWSTemplateFormatVersion": "2010-09-09",
            "Description": "IAM Role for Cloud Account Onboarding Service",
            "Parameters": {
                "ExternalId": {
                    "Type": "String",
                    "Description": "External ID for assume role",
                    "Default": external_id or "OnboardingServiceExternalId"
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
                            {
                                "Key": "Purpose",
                                "Value": "CloudAccountOnboarding"
                            },
                            {
                                "Key": "CreatedBy",
                                "Value": "OnboardingService"
                            }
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
    
    def assume_customer_role(
        self,
        customer_account_number: str,
        role_name: str,
        external_id: Optional[str] = None,
        session_name: str = "OnboardingService"
    ) -> Dict[str, Any]:
        """
        Assume IAM role in customer's AWS account
        
        Returns temporary credentials
        """
        
        role_arn = f"arn:aws:iam::{customer_account_number}:role/{role_name}"
        
        logger.info(
            f"Assuming role in customer account",
            extra={
                "customer_account": customer_account_number,
                "role_arn": role_arn,
                "session_name": session_name
            }
        )
        
        try:
            assume_role_params = {
                'RoleArn': role_arn,
                'RoleSessionName': session_name,
                'DurationSeconds': 3600  # 1 hour
            }
            
            if external_id:
                assume_role_params['ExternalId'] = external_id
            
            response = self.sts_client.assume_role(**assume_role_params)
            
            credentials = response['Credentials']
            
            logger.info(
                "Successfully assumed customer role",
                extra={
                    "customer_account": customer_account_number,
                    "expires_at": credentials['Expiration'].isoformat()
                }
            )
            
            return {
                'access_key': credentials['AccessKeyId'],
                'secret_key': credentials['SecretAccessKey'],
                'session_token': credentials['SessionToken'],
                'expires_at': credentials['Expiration'],
                'role_arn': role_arn
            }
        
        except Exception as e:
            logger.error(
                f"Failed to assume role: {str(e)}",
                extra={
                    "customer_account": customer_account_number,
                    "role_arn": role_arn
                },
                exc_info=True
            )
            raise
    
    async def discover_resources(
        self,
        customer_account_number: str,
        role_name: str,
        external_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Discover resources in customer's AWS account
        
        Returns counts and details of found resources
        """
        
        logger.info(
            f"Starting resource discovery",
            extra={"customer_account": customer_account_number}
        )
        
        try:
            # Assume role to get credentials
            credentials = self.assume_customer_role(
                customer_account_number,
                role_name,
                external_id
            )
            
            # Create clients with assumed role credentials
            ec2 = boto3.client(
                'ec2',
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            s3 = boto3.client(
                's3',
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            rds = boto3.client(
                'rds',
                aws_access_key_id=credentials['access_key'],
                aws_secret_access_key=credentials['secret_key'],
                aws_session_token=credentials['session_token']
            )
            
            resources = {
                'account_id': customer_account_number,
                'timestamp': datetime.now(UTC).isoformat(),
                'ec2_instances': [],
                's3_buckets': [],
                'rds_databases': [],
                'vpcs': [],
                'security_groups': [],
                'subnets': [],
                'summary': {}
            }
            
            # Discover EC2 instances
            try:
                response = ec2.describe_instances()
                for reservation in response.get('Reservations', []):
                    for instance in reservation.get('Instances', []):
                        resources['ec2_instances'].append({
                            'instance_id': instance['InstanceId'],
                            'instance_type': instance['InstanceType'],
                            'state': instance['State']['Name'],
                            'region': instance['Placement']['AvailabilityZone'],
                            'launch_time': instance['LaunchTime'].isoformat(),
                            'private_ip': instance.get('PrivateIpAddress'),
                            'public_ip': instance.get('PublicIpAddress')
                        })
                logger.info(
                    f"Found {len(resources['ec2_instances'])} EC2 instances",
                    extra={"customer_account": customer_account_number}
                )
            except Exception as e:
                logger.warning(
                    f"Failed to discover EC2: {str(e)}",
                    extra={"customer_account": customer_account_number}
                )
            
            # Discover S3 buckets
            try:
                response = s3.list_buckets()
                for bucket in response.get('Buckets', []):
                    resources['s3_buckets'].append({
                        'name': bucket['Name'],
                        'creation_date': bucket['CreationDate'].isoformat()
                    })
                logger.info(
                    f"Found {len(resources['s3_buckets'])} S3 buckets",
                    extra={"customer_account": customer_account_number}
                )
            except Exception as e:
                logger.warning(
                    f"Failed to discover S3: {str(e)}",
                    extra={"customer_account": customer_account_number}
                )
            
            # Discover RDS databases
            try:
                response = rds.describe_db_instances()
                for db in response.get('DBInstances', []):
                    resources['rds_databases'].append({
                        'db_instance_identifier': db['DBInstanceIdentifier'],
                        'engine': db['Engine'],
                        'db_instance_class': db['DBInstanceClass'],
                        'status': db['DBInstanceStatus'],
                        'endpoint': db.get('Endpoint', {}).get('Address')
                    })
                logger.info(
                    f"Found {len(resources['rds_databases'])} RDS databases",
                    extra={"customer_account": customer_account_number}
                )
            except Exception as e:
                logger.warning(
                    f"Failed to discover RDS: {str(e)}",
                    extra={"customer_account": customer_account_number}
                )
            
            # Discover VPCs
            try:
                response = ec2.describe_vpcs()
                for vpc in response.get('Vpcs', []):
                    resources['vpcs'].append({
                        'vpc_id': vpc['VpcId'],
                        'state': vpc['State'],
                        'cidr_block': vpc['CidrBlock']
                    })
                logger.info(
                    f"Found {len(resources['vpcs'])} VPCs",
                    extra={"customer_account": customer_account_number}
                )
            except Exception as e:
                logger.warning(f"Failed to discover VPCs: {str(e)}")
            
            # Summary
            resources['summary'] = {
                'total_ec2_instances': len(resources['ec2_instances']),
                'total_s3_buckets': len(resources['s3_buckets']),
                'total_rds_databases': len(resources['rds_databases']),
                'total_vpcs': len(resources['vpcs']),
                'discovered_at': datetime.now(UTC).isoformat()
            }
            
            logger.info(
                "Resource discovery completed",
                extra={
                    "customer_account": customer_account_number,
                    "summary": resources['summary']
                }
            )
            
            return resources
        
        except Exception as e:
            logger.error(
                f"Resource discovery failed: {str(e)}",
                extra={"customer_account": customer_account_number},
                exc_info=True
            )
            raise
    
    def generate_onboarding_url(self, template: str) -> str:
        """
        Generate CloudFormation quick-create link
        
        Returns a URL that customer can click to deploy
        """
        
        # Encode template in base64
        template_bytes = template.encode('utf-8')
        template_b64 = base64.b64encode(template_bytes).decode('utf-8')
        
        # CloudFormation quick-create URL
        region = settings.AWS_REGION or 'us-east-1'
        
        url = (
            f"https://console.aws.amazon.com/cloudformation/home"
            f"?region={region}"
            f"#/stacks/quickcreate"
            f"?templateURL=https://s3.amazonaws.com/..."
            f"&stackName=OnboardingServiceRole"
        )
        
        return url
