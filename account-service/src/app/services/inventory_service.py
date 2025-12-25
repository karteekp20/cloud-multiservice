"""Inventory Service

Discovers and inventories AWS resources in verified customer accounts.
Uses AwsAuthService for authenticated access to customer AWS accounts.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, UTC
from botocore.exceptions import ClientError

from app.models import CloudAccount, DiscoveredResource, ResourceType
from app.services.aws_auth_service import AwsAuthService
from app.core.logging import get_logger


logger = get_logger(__name__)


class InventoryService:
    """
    Manages resource inventory discovery and tracking.
    
    Uses verified account credentials to:
    - Discover EC2 instances
    - Discover S3 buckets
    - Discover RDS databases
    - Discover VPCs and networking resources
    - Track resource metadata and tags
    """
    
    def __init__(self):
        """Initialize inventory service with AWS auth service."""
        self.auth_service = AwsAuthService()
    
    async def discover_all_resources(
        self,
        account: CloudAccount,
        regions: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Discover all resource types in a verified AWS account.
        
        Args:
            account: Verified CloudAccount
            regions: List of regions to scan (None = all regions)
        
        Returns:
            Dict with discovered resources grouped by type
            {
                'account_id': str,
                'timestamp': str,
                'ec2_instances': [...],
                's3_buckets': [...],
                'rds_databases': [...],
                'vpcs': [...],
                'summary': {
                    'total_ec2': int,
                    'total_s3': int,
                    'total_rds': int,
                    'total_vpcs': int
                }
            }
        """
        
        logger.info(
            "Starting resource discovery",
            extra={
                "account_id": account.id,
                "account_name": account.account_name
            }
        )
        
        resources = {
            'account_id': account.external_account_id,
            'account_name': account.account_name,
            'timestamp': datetime.now(UTC).isoformat(),
            'ec2_instances': [],
            's3_buckets': [],
            'rds_databases': [],
            'vpcs': [],
            'security_groups': [],
            'summary': {}
        }
        
        # If no regions specified, use common ones
        if not regions:
            regions = [
                'us-east-1', 'us-west-2', 'eu-west-1',
                'ap-southeast-1', 'ap-northeast-1'
            ]
        
        # Discover resources
        try:
            await self._discover_ec2_instances(account, resources, regions)
            await self._discover_s3_buckets(account, resources)
            await self._discover_rds_databases(account, resources, regions)
            await self._discover_vpcs(account, resources, regions)
        
        except Exception as e:
            logger.error(
                f"Resource discovery failed: {str(e)}",
                extra={"account_id": account.id},
                exc_info=True
            )
            raise
        
        # Generate summary
        resources['summary'] = {
            'total_ec2_instances': len(resources['ec2_instances']),
            'total_s3_buckets': len(resources['s3_buckets']),
            'total_rds_databases': len(resources['rds_databases']),
            'total_vpcs': len(resources['vpcs']),
            'total_security_groups': len(resources['security_groups']),
            'discovered_at': datetime.now(UTC).isoformat()
        }
        
        logger.info(
            "Resource discovery completed",
            extra={
                "account_id": account.id,
                "summary": resources['summary']
            }
        )
        
        return resources
    
    async def _discover_ec2_instances(
        self,
        account: CloudAccount,
        resources: Dict[str, Any],
        regions: List[str]
    ) -> None:
        """Discover EC2 instances across regions."""
        
        logger.debug("Discovering EC2 instances", extra={"account_id": account.id})
        
        for region in regions:
            try:
                ec2_client = self.auth_service.get_ec2_client(
                    account,
                    region=region
                )
                
                if not ec2_client:
                    continue
                
                response = ec2_client.describe_instances()
                
                for reservation in response.get('Reservations', []):
                    for instance in reservation.get('Instances', []):
                        resources['ec2_instances'].append({
                            'instance_id': instance['InstanceId'],
                            'instance_type': instance['InstanceType'],
                            'state': instance['State']['Name'],
                            'region': region,
                            'availability_zone': instance['Placement']['AvailabilityZone'],
                            'launch_time': instance['LaunchTime'].isoformat(),
                            'private_ip': instance.get('PrivateIpAddress'),
                            'public_ip': instance.get('PublicIpAddress'),
                            'tags': {
                                tag['Key']: tag['Value']
                                for tag in instance.get('Tags', [])
                            }
                        })
                
                logger.debug(
                    f"Found {len(resources['ec2_instances'])} EC2 instances in {region}",
                    extra={"account_id": account.id}
                )
            
            except ClientError as e:
                logger.warning(
                    f"Failed to discover EC2 in {region}: {e}",
                    extra={"account_id": account.id}
                )
            except Exception as e:
                logger.warning(
                    f"Error discovering EC2 in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
    
    async def _discover_s3_buckets(
        self,
        account: CloudAccount,
        resources: Dict[str, Any]
    ) -> None:
        """Discover S3 buckets."""
        
        logger.debug("Discovering S3 buckets", extra={"account_id": account.id})
        
        try:
            s3_client = self.auth_service.get_s3_client(account)
            
            if not s3_client:
                return
            
            response = s3_client.list_buckets()
            
            for bucket in response.get('Buckets', []):
                # Get bucket location
                location = 'us-east-1'
                try:
                    loc_response = s3_client.get_bucket_location(
                        Bucket=bucket['Name']
                    )
                    location = loc_response['LocationConstraint'] or 'us-east-1'
                except:
                    pass
                
                # Get bucket tags
                tags = {}
                try:
                    tag_response = s3_client.get_bucket_tagging(
                        Bucket=bucket['Name']
                    )
                    tags = {
                        tag['Key']: tag['Value']
                        for tag in tag_response.get('TagSet', [])
                    }
                except:
                    pass
                
                resources['s3_buckets'].append({
                    'name': bucket['Name'],
                    'creation_date': bucket['CreationDate'].isoformat(),
                    'region': location,
                    'tags': tags
                })
            
            logger.debug(
                f"Found {len(resources['s3_buckets'])} S3 buckets",
                extra={"account_id": account.id}
            )
        
        except Exception as e:
            logger.warning(
                f"Failed to discover S3 buckets: {str(e)}",
                extra={"account_id": account.id}
            )
    
    async def _discover_rds_databases(
        self,
        account: CloudAccount,
        resources: Dict[str, Any],
        regions: List[str]
    ) -> None:
        """Discover RDS databases across regions."""
        
        logger.debug("Discovering RDS databases", extra={"account_id": account.id})
        
        for region in regions:
            try:
                rds_client = self.auth_service.get_rds_client(
                    account,
                    region=region
                )
                
                if not rds_client:
                    continue
                
                response = rds_client.describe_db_instances()
                
                for db in response.get('DBInstances', []):
                    resources['rds_databases'].append({
                        'db_instance_identifier': db['DBInstanceIdentifier'],
                        'engine': db['Engine'],
                        'engine_version': db['EngineVersion'],
                        'db_instance_class': db['DBInstanceClass'],
                        'status': db['DBInstanceStatus'],
                        'region': region,
                        'endpoint': db.get('Endpoint', {}).get('Address'),
                        'port': db.get('Endpoint', {}).get('Port'),
                        'allocated_storage': db.get('AllocatedStorage'),
                        'tags': {
                            tag['Key']: tag['Value']
                            for tag in db.get('TagList', [])
                        }
                    })
                
                logger.debug(
                    f"Found {len(resources['rds_databases'])} RDS databases in {region}",
                    extra={"account_id": account.id}
                )
            
            except ClientError as e:
                logger.warning(
                    f"Failed to discover RDS in {region}: {e}",
                    extra={"account_id": account.id}
                )
            except Exception as e:
                logger.warning(
                    f"Error discovering RDS in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
    
    async def _discover_vpcs(
        self,
        account: CloudAccount,
        resources: Dict[str, Any],
        regions: List[str]
    ) -> None:
        """Discover VPCs and networking resources."""
        
        logger.debug("Discovering VPCs", extra={"account_id": account.id})
        
        for region in regions:
            try:
                ec2_client = self.auth_service.get_ec2_client(
                    account,
                    region=region
                )
                
                if not ec2_client:
                    continue
                
                # Discover VPCs
                vpc_response = ec2_client.describe_vpcs()
                
                for vpc in vpc_response.get('Vpcs', []):
                    resources['vpcs'].append({
                        'vpc_id': vpc['VpcId'],
                        'state': vpc['State'],
                        'cidr_block': vpc['CidrBlock'],
                        'region': region,
                        'tags': {
                            tag['Key']: tag['Value']
                            for tag in vpc.get('Tags', [])
                        }
                    })
                
                # Discover Security Groups
                sg_response = ec2_client.describe_security_groups()
                
                for sg in sg_response.get('SecurityGroups', []):
                    resources['security_groups'].append({
                        'group_id': sg['GroupId'],
                        'group_name': sg['GroupName'],
                        'region': region,
                        'vpc_id': sg.get('VpcId'),
                        'tags': {
                            tag['Key']: tag['Value']
                            for tag in sg.get('Tags', [])
                        }
                    })
                
                logger.debug(
                    f"Found {len(resources['vpcs'])} VPCs and "
                    f"{len(resources['security_groups'])} security groups in {region}",
                    extra={"account_id": account.id}
                )
            
            except Exception as e:
                logger.warning(
                    f"Failed to discover VPCs in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
