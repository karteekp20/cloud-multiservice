"""Multi-Cloud Handler Abstraction

Maps resources between different cloud providers to a unified interface.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Type
from datetime import datetime
from enum import Enum

from app.inventory.models_multicloud import (
    CloudProvider,
    ResourceType,
    ResourceState,
    DiscoveredResource,
    EC2Instance,
    S3Bucket,
    AzureVirtualMachine,
    AzureStorageAccount,
    GCPComputeInstance,
    GCPCloudStorage,
)


class CloudResourceMapper(ABC):
    """Abstract base for mapping cloud resources to unified format"""
    
    @property
    @abstractmethod
    def cloud_provider(self) -> CloudProvider:
        """The cloud provider this mapper handles"""
        pass
    
    @abstractmethod
    def map_compute_instance(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map cloud compute instance to unified format"""
        pass
    
    @abstractmethod
    def map_storage(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map cloud storage to unified format"""
        pass
    
    @abstractmethod
    def map_database(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map cloud database to unified format"""
        pass
    
    @abstractmethod
    def map_network(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map cloud network resources to unified format"""
        pass


class AWSResourceMapper(CloudResourceMapper):
    """Maps AWS resources to unified format"""
    
    @property
    def cloud_provider(self) -> CloudProvider:
        return CloudProvider.AWS
    
    def map_compute_instance(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map EC2 instance"""
        instance = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AWS,
            resource_type=ResourceType.COMPUTE_INSTANCE,
            resource_id=instance.get('InstanceId'),
            resource_name=instance.get('Tags', [{}])[0].get('Value'),
            region=instance.get('Placement', {}).get('AvailabilityZone', '').rstrip('abcdefghijklmnopqrstuvwxyz'),
            availability_zone=instance.get('Placement', {}).get('AvailabilityZone'),
            state=self._map_instance_state(instance.get('State', {}).get('Name')),
            created_at=instance.get('LaunchTime', datetime.utcnow()),
            resource_data=instance,
            tags=self._extract_tags(instance.get('Tags', [])),
        )
    
    def map_storage(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map S3 bucket"""
        bucket = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AWS,
            resource_type=ResourceType.OBJECT_STORAGE,
            resource_id=bucket.get('Name'),
            resource_name=bucket.get('Name'),
            region=bucket.get('Region', 'us-east-1'),
            state=ResourceState.RUNNING,  # S3 buckets don't have states
            created_at=bucket.get('CreationDate', datetime.utcnow()),
            resource_data=bucket,
            tags={},  # S3 tags are separate API call
        )
    
    def map_database(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map RDS instance"""
        db = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AWS,
            resource_type=ResourceType.DATABASE,
            resource_id=db.get('DBInstanceIdentifier'),
            resource_name=db.get('DBInstanceIdentifier'),
            region=db.get('AvailabilityZone', '').rstrip('abcdefghijklmnopqrstuvwxyz'),
            availability_zone=db.get('AvailabilityZone'),
            state=self._map_db_state(db.get('DBInstanceStatus')),
            created_at=db.get('InstanceCreateTime', datetime.utcnow()),
            resource_data=db,
            tags=self._extract_db_tags(db.get('TagList', [])),
        )
    
    def map_network(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map VPC/Security Group"""
        # Determine type
        if 'VpcId' in raw_resource:
            # It's a VPC
            resource_type = ResourceType.VIRTUAL_NETWORK
            resource_id = raw_resource.get('VpcId')
        else:
            # It's a security group
            resource_type = ResourceType.SECURITY_GROUP
            resource_id = raw_resource.get('GroupId')
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AWS,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_name=raw_resource.get('Tags', [{}])[0].get('Value'),
            region='global',  # VPCs/SGs are regional but marked global here
            state=ResourceState.RUNNING,
            created_at=datetime.utcnow(),
            resource_data=raw_resource,
            tags=self._extract_tags(raw_resource.get('Tags', [])),
        )
    
    @staticmethod
    def _map_instance_state(aws_state: str) -> ResourceState:
        """Map AWS instance state to unified state"""
        state_map = {
            'running': ResourceState.RUNNING,
            'stopped': ResourceState.STOPPED,
            'pending': ResourceState.PENDING,
            'terminated': ResourceState.TERMINATED,
        }
        return state_map.get(aws_state, ResourceState.UNKNOWN)
    
    @staticmethod
    def _map_db_state(aws_state: str) -> ResourceState:
        """Map AWS RDS state to unified state"""
        if 'available' in aws_state.lower():
            return ResourceState.RUNNING
        elif 'creating' in aws_state.lower():
            return ResourceState.PENDING
        elif 'deleting' in aws_state.lower():
            return ResourceState.TERMINATED
        else:
            return ResourceState.UNKNOWN
    
    @staticmethod
    def _extract_tags(tag_list: List[Dict[str, str]]) -> Dict[str, str]:
        """Extract AWS tags to dict"""
        return {tag.get('Key'): tag.get('Value') for tag in tag_list if tag.get('Key')}
    
    @staticmethod
    def _extract_db_tags(tag_list: List[Dict[str, str]]) -> Dict[str, str]:
        """Extract RDS tags to dict"""
        return {tag.get('Key'): tag.get('Value') for tag in tag_list if tag.get('Key')}


class AzureResourceMapper(CloudResourceMapper):
    """Maps Azure resources to unified format"""
    
    @property
    def cloud_provider(self) -> CloudProvider:
        return CloudProvider.AZURE
    
    def map_compute_instance(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map Azure VM"""
        vm = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AZURE,
            resource_type=ResourceType.COMPUTE_INSTANCE,
            resource_id=vm.get('id'),
            resource_name=vm.get('name'),
            region=vm.get('location'),
            state=self._map_vm_state(vm.get('properties', {}).get('provisioningState')),
            created_at=datetime.utcnow(),
            resource_data=vm,
            tags=vm.get('tags', {}),
        )
    
    def map_storage(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map Azure Storage Account"""
        storage = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AZURE,
            resource_type=ResourceType.OBJECT_STORAGE,
            resource_id=storage.get('id'),
            resource_name=storage.get('name'),
            region=storage.get('location'),
            state=ResourceState.RUNNING,
            created_at=datetime.utcnow(),
            resource_data=storage,
            tags=storage.get('tags', {}),
        )
    
    def map_database(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map Azure Database"""
        db = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AZURE,
            resource_type=ResourceType.DATABASE,
            resource_id=db.get('id'),
            resource_name=db.get('name'),
            region=db.get('location'),
            state=self._map_db_state(db.get('properties', {}).get('state')),
            created_at=datetime.utcnow(),
            resource_data=db,
            tags=db.get('tags', {}),
        )
    
    def map_network(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map Azure VNet/NSG"""
        if 'subnets' in raw_resource.get('properties', {}):
            # It's a VNet
            resource_type = ResourceType.VIRTUAL_NETWORK
        else:
            # It's an NSG
            resource_type = ResourceType.SECURITY_GROUP
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.AZURE,
            resource_type=resource_type,
            resource_id=raw_resource.get('id'),
            resource_name=raw_resource.get('name'),
            region=raw_resource.get('location'),
            state=ResourceState.RUNNING,
            created_at=datetime.utcnow(),
            resource_data=raw_resource,
            tags=raw_resource.get('tags', {}),
        )
    
    @staticmethod
    def _map_vm_state(azure_state: str) -> ResourceState:
        """Map Azure VM state"""
        if 'running' in azure_state.lower():
            return ResourceState.RUNNING
        elif 'deallocated' in azure_state.lower():
            return ResourceState.STOPPED
        elif 'succeeded' in azure_state.lower():
            return ResourceState.RUNNING
        else:
            return ResourceState.UNKNOWN
    
    @staticmethod
    def _map_db_state(azure_state: str) -> ResourceState:
        """Map Azure database state"""
        if 'ready' in azure_state.lower():
            return ResourceState.RUNNING
        else:
            return ResourceState.UNKNOWN


class GCPResourceMapper(CloudResourceMapper):
    """Maps GCP resources to unified format"""
    
    @property
    def cloud_provider(self) -> CloudProvider:
        return CloudProvider.GCP
    
    def map_compute_instance(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map GCP Compute Instance"""
        instance = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.GCP,
            resource_type=ResourceType.COMPUTE_INSTANCE,
            resource_id=instance.get('id'),
            resource_name=instance.get('name'),
            region=instance.get('zone', '').rpartition('/')[2].rstrip('abcdefghijklmnopqrstuvwxyz0123456789-'),
            availability_zone=instance.get('zone', '').rpartition('/')[2],
            state=self._map_instance_state(instance.get('status')),
            created_at=datetime.utcnow(),
            resource_data=instance,
            tags=self._extract_labels(instance.get('labels', {})),
        )
    
    def map_storage(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map GCP Cloud Storage"""
        bucket = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.GCP,
            resource_type=ResourceType.OBJECT_STORAGE,
            resource_id=bucket.get('id'),
            resource_name=bucket.get('name'),
            region=bucket.get('location', 'us-central1'),
            state=ResourceState.RUNNING,
            created_at=datetime.utcnow(),
            resource_data=bucket,
            tags=self._extract_labels(bucket.get('labels', {})),
        )
    
    def map_database(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map GCP Cloud SQL"""
        db = raw_resource
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.GCP,
            resource_type=ResourceType.DATABASE,
            resource_id=db.get('name'),
            resource_name=db.get('name'),
            region=db.get('region'),
            state=self._map_db_state(db.get('state')),
            created_at=datetime.utcnow(),
            resource_data=db,
            tags=self._extract_labels(db.get('settings', {}).get('userLabels', {})),
        )
    
    def map_network(self, raw_resource: Dict[str, Any]) -> DiscoveredResource:
        """Map GCP VPC/Firewall"""
        if 'autoCreateSubnetworks' in raw_resource:
            # It's a VPC
            resource_type = ResourceType.VIRTUAL_NETWORK
        else:
            # It's a firewall rule
            resource_type = ResourceType.SECURITY_GROUP
        
        return DiscoveredResource(
            cloud_provider=CloudProvider.GCP,
            resource_type=resource_type,
            resource_id=raw_resource.get('id'),
            resource_name=raw_resource.get('name'),
            region='global',
            state=ResourceState.RUNNING,
            created_at=datetime.utcnow(),
            resource_data=raw_resource,
            tags=self._extract_labels(raw_resource.get('labels', {})),
        )
    
    @staticmethod
    def _map_instance_state(gcp_state: str) -> ResourceState:
        """Map GCP instance state"""
        state_map = {
            'RUNNING': ResourceState.RUNNING,
            'TERMINATED': ResourceState.STOPPED,
            'PROVISIONING': ResourceState.PENDING,
            'STAGING': ResourceState.PENDING,
        }
        return state_map.get(gcp_state, ResourceState.UNKNOWN)
    
    @staticmethod
    def _map_db_state(gcp_state: str) -> ResourceState:
        """Map GCP database state"""
        state_map = {
            'RUNNABLE': ResourceState.RUNNING,
            'SUSPENDED': ResourceState.STOPPED,
            'FAILED': ResourceState.FAILED,
        }
        return state_map.get(gcp_state, ResourceState.UNKNOWN)
    
    @staticmethod
    def _extract_labels(labels: Dict[str, str]) -> Dict[str, str]:
        """Extract GCP labels"""
        return labels or {}


class ResourceMapperRegistry:
    """Registry for cloud resource mappers"""
    
    _mappers: Dict[CloudProvider, CloudResourceMapper] = {
        CloudProvider.AWS: AWSResourceMapper(),
        CloudProvider.AZURE: AzureResourceMapper(),
        CloudProvider.GCP: GCPResourceMapper(),
    }
    
    @classmethod
    def get_mapper(cls, provider: CloudProvider) -> CloudResourceMapper:
        """Get mapper for a cloud provider"""
        mapper = cls._mappers.get(provider)
        if not mapper:
            raise ValueError(f"No mapper for provider: {provider}")
        return mapper
    
    @classmethod
    def register_mapper(cls, provider: CloudProvider, mapper: CloudResourceMapper):
        """Register a custom mapper"""
        cls._mappers[provider] = mapper
