"""Resource Registry

Factory pattern for managing different resource types and their handlers.
Provides extensible architecture for adding new resource types.
"""

from typing import Dict, Type, Optional, Any
from abc import ABC, abstractmethod
from datetime import datetime, UTC

from app.inventory.models import (
    EC2Instance, S3Bucket, RDSInstance, SecurityGroup, IAMRole, VPC
)
from app.core.logging import get_logger


logger = get_logger(__name__)


class ResourceHandler(ABC):
    """Abstract base class for resource handlers"""
    
    resource_type: str
    model_class: Type
    
    @abstractmethod
    async def discover(self, account, client, **kwargs) -> list:
        """Discover resources of this type"""
        pass
    
    @abstractmethod
    def parse_resource(self, raw_resource: Dict[str, Any]) -> Dict[str, Any]:
        """Parse raw AWS response into model fields"""
        pass


class EC2Handler(ResourceHandler):
    """EC2 Instance resource handler"""
    
    resource_type = "ec2"
    model_class = EC2Instance
    
    async def discover(self, account, client, regions: list = None) -> list:
        """Discover EC2 instances across regions"""
        instances = []
        
        if not regions:
            regions = ['us-east-1', 'us-west-2', 'eu-west-1']
        
        for region in regions:
            try:
                # Create region-specific client
                ec2_client = client.get_ec2_client(account, region=region)
                
                if not ec2_client:
                    continue
                
                response = ec2_client.describe_instances()
                
                for reservation in response.get('Reservations', []):
                    for instance in reservation.get('Instances', []):
                        parsed = self.parse_resource(instance)
                        parsed['cloud_account_id'] = account.id
                        parsed['region'] = region
                        instances.append(parsed)
                
                logger.debug(
                    f"Discovered {len(instances)} EC2 instances in {region}",
                    extra={"account_id": account.id}
                )
            
            except Exception as e:
                logger.warning(
                    f"Failed to discover EC2 in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
        
        return instances
    
    def parse_resource(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Parse EC2 instance from AWS API response"""
        return {
            'instance_id': raw['InstanceId'],
            'instance_name': next(
                (tag['Value'] for tag in raw.get('Tags', []) if tag['Key'] == 'Name'),
                None
            ),
            'instance_type': raw['InstanceType'],
            'state': raw['State']['Name'].lower(),
            'availability_zone': raw['Placement']['AvailabilityZone'],
            'private_ip': raw.get('PrivateIpAddress'),
            'public_ip': raw.get('PublicIpAddress'),
            'vpc_id': raw.get('VpcId'),
            'subnet_id': raw.get('SubnetId'),
            'security_groups': [sg['GroupId'] for sg in raw.get('SecurityGroups', [])],
            'root_volume_id': next(
                (bd['Ebs']['VolumeId'] for bd in raw.get('BlockDeviceMappings', [])
                 if bd.get('DeviceName') == raw.get('RootDeviceName')),
                None
            ),
            'ami_id': raw.get('ImageId'),
            'kernel_id': raw.get('KernelId'),
            'launch_time': raw['LaunchTime'],
            'platform': raw.get('Platform', 'linux'),
            'metadata': {
                'cpu_count': raw.get('CpuOptions', {}).get('CoreCount'),
                'memory_gb': self._get_instance_memory(raw['InstanceType'])
            },
            'tags': {tag['Key']: tag['Value'] for tag in raw.get('Tags', [])}
        }
    
    def _get_instance_memory(self, instance_type: str) -> Optional[int]:
        """Get approximate memory for instance type"""
        memory_map = {
            't2.micro': 1, 't2.small': 2, 't2.medium': 4,
            't3.micro': 1, 't3.small': 2, 't3.medium': 4,
            'm5.large': 8, 'm5.xlarge': 16, 'm5.2xlarge': 32,
            'c5.large': 4, 'c5.xlarge': 8, 'c5.2xlarge': 16,
        }
        return memory_map.get(instance_type)


class S3Handler(ResourceHandler):
    """S3 Bucket resource handler"""
    
    resource_type = "s3"
    model_class = S3Bucket
    
    async def discover(self, account, client, **kwargs) -> list:
        """Discover S3 buckets"""
        buckets = []
        
        try:
            s3_client = client.get_s3_client(account)
            
            if not s3_client:
                return buckets
            
            response = s3_client.list_buckets()
            
            for bucket in response.get('Buckets', []):
                try:
                    parsed = self.parse_resource(bucket)
                    parsed['cloud_account_id'] = account.id
                    
                    # Get bucket location
                    loc_resp = s3_client.get_bucket_location(Bucket=bucket['Name'])
                    parsed['region'] = loc_resp['LocationConstraint'] or 'us-east-1'
                    
                    # Get encryption
                    try:
                        enc_resp = s3_client.get_bucket_encryption(Bucket=bucket['Name'])
                        parsed['encryption_enabled'] = True
                        if enc_resp.get('ServerSideEncryptionConfiguration'):
                            rule = enc_resp['ServerSideEncryptionConfiguration']['Rules'][0]
                            parsed['encryption_algorithm'] = rule['ApplyServerSideEncryptionByDefault']['SSEAlgorithm']
                    except:
                        pass
                    
                    # Get public access block
                    try:
                        pab_resp = s3_client.get_public_access_block(Bucket=bucket['Name'])
                        pab = pab_resp['PublicAccessBlockConfiguration']
                        parsed['block_public_acls'] = pab.get('BlockPublicAcls', True)
                        parsed['block_public_policy'] = pab.get('BlockPublicPolicy', True)
                        parsed['ignore_public_acls'] = pab.get('IgnorePublicAcls', True)
                        parsed['restrict_public_buckets'] = pab.get('RestrictPublicBuckets', True)
                    except:
                        pass
                    
                    buckets.append(parsed)
                
                except Exception as e:
                    logger.warning(
                        f"Failed to parse S3 bucket {bucket['Name']}: {str(e)}",
                        extra={"account_id": account.id}
                    )
            
            logger.debug(
                f"Discovered {len(buckets)} S3 buckets",
                extra={"account_id": account.id}
            )
        
        except Exception as e:
            logger.warning(
                f"Failed to discover S3 buckets: {str(e)}",
                extra={"account_id": account.id}
            )
        
        return buckets
    
    def parse_resource(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Parse S3 bucket from AWS API response"""
        return {
            'bucket_name': raw['Name'],
            'creation_date': raw['CreationDate'],
            'region': 'us-east-1',  # Will be overridden
            'encryption_enabled': False,
            'block_public_acls': True,
            'block_public_policy': True,
            'ignore_public_acls': True,
            'restrict_public_buckets': True,
            'metadata': {},
            'tags': {}
        }


class RDSHandler(ResourceHandler):
    """RDS Instance resource handler"""
    
    resource_type = "rds"
    model_class = RDSInstance
    
    async def discover(self, account, client, regions: list = None) -> list:
        """Discover RDS instances across regions"""
        instances = []
        
        if not regions:
            regions = ['us-east-1', 'us-west-2', 'eu-west-1']
        
        for region in regions:
            try:
                rds_client = client.get_rds_client(account, region=region)
                
                if not rds_client:
                    continue
                
                response = rds_client.describe_db_instances()
                
                for db in response.get('DBInstances', []):
                    parsed = self.parse_resource(db)
                    parsed['cloud_account_id'] = account.id
                    parsed['region'] = region
                    instances.append(parsed)
                
                logger.debug(
                    f"Discovered {len(instances)} RDS instances in {region}",
                    extra={"account_id": account.id}
                )
            
            except Exception as e:
                logger.warning(
                    f"Failed to discover RDS in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
        
        return instances
    
    def parse_resource(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Parse RDS instance from AWS API response"""
        return {
            'db_instance_identifier': raw['DBInstanceIdentifier'],
            'engine': raw['Engine'],
            'engine_version': raw['EngineVersion'],
            'db_instance_class': raw['DBInstanceClass'],
            'state': raw['DBInstanceStatus'].lower(),
            'availability_zone': raw.get('AvailabilityZone', ''),
            'multi_az_enabled': raw.get('MultiAZ', False),
            'endpoint_address': raw.get('Endpoint', {}).get('Address'),
            'endpoint_port': raw.get('Endpoint', {}).get('Port'),
            'publicly_accessible': raw.get('PubliclyAccessible', False),
            'allocated_storage': raw.get('AllocatedStorage', 0),
            'storage_type': raw.get('StorageType'),
            'iops': raw.get('Iops'),
            'encryption_enabled': raw.get('StorageEncrypted', False),
            'encryption_kms_key_id': raw.get('KmsKeyId'),
            'security_groups': [sg['VpcSecurityGroupId'] for sg in raw.get('VpcSecurityGroups', [])],
            'metadata': {
                'backup_retention': raw.get('BackupRetentionPeriod'),
                'preferred_backup_window': raw.get('PreferredBackupWindow'),
                'auto_minor_version_upgrade': raw.get('AutoMinorVersionUpgrade'),
            },
            'tags': {tag['Key']: tag['Value'] for tag in raw.get('TagList', [])}
        }


class SecurityGroupHandler(ResourceHandler):
    """Security Group resource handler"""
    
    resource_type = "security_group"
    model_class = SecurityGroup
    
    async def discover(self, account, client, regions: list = None) -> list:
        """Discover security groups"""
        sgs = []
        
        if not regions:
            regions = ['us-east-1', 'us-west-2', 'eu-west-1']
        
        for region in regions:
            try:
                ec2_client = client.get_ec2_client(account, region=region)
                
                if not ec2_client:
                    continue
                
                response = ec2_client.describe_security_groups()
                
                for sg in response.get('SecurityGroups', []):
                    parsed = self.parse_resource(sg)
                    parsed['cloud_account_id'] = account.id
                    parsed['region'] = region
                    sgs.append(parsed)
                
                logger.debug(
                    f"Discovered {len(sgs)} security groups in {region}",
                    extra={"account_id": account.id}
                )
            
            except Exception as e:
                logger.warning(
                    f"Failed to discover security groups in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
        
        return sgs
    
    def parse_resource(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Parse security group from AWS API response"""
        return {
            'group_id': raw['GroupId'],
            'group_name': raw['GroupName'],
            'description': raw.get('Description'),
            'vpc_id': raw.get('VpcId'),
            'inbound_rules': [self._parse_rule(rule) for rule in raw.get('IpPermissions', [])],
            'outbound_rules': [self._parse_rule(rule) for rule in raw.get('IpPermissionsEgress', [])],
            'metadata': {},
            'tags': {tag['Key']: tag['Value'] for tag in raw.get('Tags', [])}
        }
    
    def _parse_rule(self, rule: Dict[str, Any]) -> Dict[str, Any]:
        """Parse security group rule"""
        return {
            'protocol': rule.get('IpProtocol'),
            'from_port': rule.get('FromPort'),
            'to_port': rule.get('ToPort'),
            'ipv4_ranges': [r.get('CidrIp') for r in rule.get('IpRanges', [])],
            'ipv6_ranges': [r.get('CidrIpv6') for r in rule.get('Ipv6Ranges', [])],
            'user_id_group_pairs': rule.get('UserIdGroupPairs', [])
        }


class IAMRoleHandler(ResourceHandler):
    """IAM Role resource handler"""
    
    resource_type = "iam_role"
    model_class = IAMRole
    
    async def discover(self, account, client, **kwargs) -> list:
        """Discover IAM roles"""
        roles = []
        
        try:
            iam_client = client.get_iam_client(account)
            
            if not iam_client:
                return roles
            
            response = iam_client.list_roles()
            
            for role in response.get('Roles', []):
                try:
                    parsed = self.parse_resource(role)
                    parsed['cloud_account_id'] = account.id
                    
                    # Get attached policies
                    policies_resp = iam_client.list_attached_role_policies(RoleName=role['RoleName'])
                    parsed['attached_policies'] = [
                        p['PolicyArn'] for p in policies_resp.get('AttachedPolicies', [])
                    ]
                    
                    roles.append(parsed)
                
                except Exception as e:
                    logger.warning(f"Failed to parse IAM role {role['RoleName']}: {str(e)}")
            
            logger.debug(
                f"Discovered {len(roles)} IAM roles",
                extra={"account_id": account.id}
            )
        
        except Exception as e:
            logger.warning(
                f"Failed to discover IAM roles: {str(e)}",
                extra={"account_id": account.id}
            )
        
        return roles
    
    def parse_resource(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Parse IAM role from AWS API response"""
        return {
            'role_id': raw['RoleId'],
            'role_name': raw['RoleName'],
            'role_arn': raw['Arn'],
            'description': raw.get('Description'),
            'trust_policy': raw.get('AssumeRolePolicyDocument', {}),
            'create_date': raw['CreateDate'],
            'metadata': {},
            'tags': {tag['Key']: tag['Value'] for tag in raw.get('Tags', [])}
        }


class VPCHandler(ResourceHandler):
    """VPC resource handler"""
    
    resource_type = "vpc"
    model_class = VPC
    
    async def discover(self, account, client, regions: list = None) -> list:
        """Discover VPCs"""
        vpcs = []
        
        if not regions:
            regions = ['us-east-1', 'us-west-2', 'eu-west-1']
        
        for region in regions:
            try:
                ec2_client = client.get_ec2_client(account, region=region)
                
                if not ec2_client:
                    continue
                
                response = ec2_client.describe_vpcs()
                
                for vpc in response.get('Vpcs', []):
                    parsed = self.parse_resource(vpc)
                    parsed['cloud_account_id'] = account.id
                    parsed['region'] = region
                    vpcs.append(parsed)
                
                logger.debug(
                    f"Discovered {len(vpcs)} VPCs in {region}",
                    extra={"account_id": account.id}
                )
            
            except Exception as e:
                logger.warning(
                    f"Failed to discover VPCs in {region}: {str(e)}",
                    extra={"account_id": account.id}
                )
        
        return vpcs
    
    def parse_resource(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        """Parse VPC from AWS API response"""
        return {
            'vpc_id': raw['VpcId'],
            'state': raw['State'].lower(),
            'cidr_block': raw['CidrBlock'],
            'secondary_cidr_blocks': [
                assoc['CidrBlock'] for assoc in raw.get('Ipv6CidrBlockAssociationSet', [])
            ],
            'dns_hostnames_enabled': raw.get('IsDefault', False),
            'dns_support_enabled': raw.get('IsDefault', False),
            'metadata': {
                'is_default': raw.get('IsDefault'),
            },
            'tags': {tag['Key']: tag['Value'] for tag in raw.get('Tags', [])}
        }


class ResourceRegistry:
    """Registry for all resource handlers"""
    
    def __init__(self):
        """Initialize with built-in handlers"""
        self._handlers: Dict[str, ResourceHandler] = {}
        
        # Register built-in handlers
        self.register(EC2Handler())
        self.register(S3Handler())
        self.register(RDSHandler())
        self.register(SecurityGroupHandler())
        self.register(IAMRoleHandler())
        self.register(VPCHandler())
    
    def register(self, handler: ResourceHandler) -> None:
        """Register a resource handler"""
        self._handlers[handler.resource_type] = handler
        logger.debug(f"Registered resource handler: {handler.resource_type}")
    
    def get_handler(self, resource_type: str) -> Optional[ResourceHandler]:
        """Get handler for resource type"""
        return self._handlers.get(resource_type)
    
    def get_all_handlers(self) -> Dict[str, ResourceHandler]:
        """Get all registered handlers"""
        return self._handlers.copy()
    
    def list_resource_types(self) -> list:
        """List all registered resource types"""
        return list(self._handlers.keys())
