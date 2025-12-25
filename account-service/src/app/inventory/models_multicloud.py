"""Multi-Cloud Resource Models

Supports AWS, Azure, and GCP with:
- Specialized tables for high-query resources
- Generic table for flexible resource types
- Cloud-agnostic base structures
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum

from sqlmodel import SQLModel, Field, Column, JSON, Relationship, ForeignKey
from sqlalchemy import Index, String


class CloudProvider(str, Enum):
    """Supported cloud providers"""
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"


class ResourceType(str, Enum):
    """Universal resource types across clouds"""
    # Compute
    COMPUTE_INSTANCE = "compute_instance"  # EC2, VM, GCE
    CONTAINER_CLUSTER = "container_cluster"  # EKS, AKS, GKE
    SERVERLESS_FUNCTION = "serverless_function"  # Lambda, Functions, Cloud Functions
    
    # Storage
    OBJECT_STORAGE = "object_storage"  # S3, Blob Storage, Cloud Storage
    BLOCK_STORAGE = "block_storage"  # EBS, Managed Disks, Persistent Disks
    DATABASE = "database"  # RDS, CosmosDB, Cloud SQL
    
    # Network
    VIRTUAL_NETWORK = "virtual_network"  # VPC, VNet, VPC
    SECURITY_GROUP = "security_group"  # SG, NSG, Firewall Rules
    LOAD_BALANCER = "load_balancer"  # ELB, LB, Cloud LB
    
    # Identity
    IDENTITY_ROLE = "identity_role"  # IAM Role, Role, Custom Role
    IDENTITY_USER = "identity_user"  # IAM User, User
    SERVICE_PRINCIPAL = "service_principal"  # Service Account, Service Principal


class ResourceState(str, Enum):
    """Universal resource states"""
    RUNNING = "running"
    STOPPED = "stopped"
    PENDING = "pending"
    TERMINATED = "terminated"
    FAILED = "failed"
    UNKNOWN = "unknown"


# Import DiscoveredResource from main models instead of redefining
# This avoids duplicate table definition error in SQLAlchemy metadata
from app.models import DiscoveredResource  # noqa: F401


# ============================================================================
# AWS SPECIALIZED TABLES (for high-query resources)
# ============================================================================

class EC2Instance(SQLModel, table=True):
    """EC2 Instance - specialized table for performance
    
    While stored in generic DiscoveredResource, high-query fields
    are duplicated here for efficient indexing and filtering.
    """
    __tablename__ = "ec2_instances"
    __table_args__ = (
        Index("idx_ec2_account_region", "cloud_account_id", "region"),
        Index("idx_ec2_instance_id", "instance_id", unique=True),
        Index("idx_ec2_state", "state"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Instance identification
    instance_id: str = Field(max_length=50, unique=True)
    instance_name: Optional[str] = Field(default=None, max_length=255)
    instance_type: str = Field(max_length=50)
    state: ResourceState = Field(default=ResourceState.UNKNOWN)
    
    # Location
    region: str = Field(max_length=50)
    availability_zone: str = Field(max_length=100)
    
    # Network
    private_ip: Optional[str] = Field(default=None, max_length=45)
    public_ip: Optional[str] = Field(default=None, max_length=45)
    vpc_id: Optional[str] = Field(default=None, max_length=50)
    subnet_id: Optional[str] = Field(default=None, max_length=50)
    security_groups: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="List of security group IDs"
    )
    
    # Storage
    root_volume_id: Optional[str] = Field(default=None, max_length=50)
    root_volume_size: Optional[int] = Field(default=None, description="GiB")
    root_volume_type: Optional[str] = Field(default=None, max_length=50)
    
    # OS & Configuration
    platform: Optional[str] = Field(default=None, max_length=50, description="windows/linux")
    ami_id: Optional[str] = Field(default=None, max_length=50)
    kernel_id: Optional[str] = Field(default=None, max_length=50)
    
    # Metadata
    launch_time: datetime
    resource_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Additional metadata from AWS"
    )
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_scanned: Optional[datetime] = Field(default=None)


class S3Bucket(SQLModel, table=True):
    """S3 Bucket - specialized table"""
    __tablename__ = "s3_buckets"
    __table_args__ = (
        Index("idx_s3_account_name", "cloud_account_id", "bucket_name", unique=True),
        Index("idx_s3_region", "region"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Bucket info
    bucket_name: str = Field(max_length=255, unique=True)
    region: str = Field(max_length=50)
    creation_date: datetime
    
    # Access control
    versioning_enabled: bool = Field(default=False)
    mfa_delete_enabled: bool = Field(default=False)
    encryption_enabled: bool = Field(default=False)
    encryption_algorithm: Optional[str] = Field(default=None, max_length=50)
    
    # Public access
    block_public_acls: bool = Field(default=True)
    block_public_policy: bool = Field(default=True)
    ignore_public_acls: bool = Field(default=True)
    restrict_public_buckets: bool = Field(default=True)
    
    # Lifecycle & Policy
    lifecycle_rules: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    bucket_policy: Optional[str] = Field(default=None, description="JSON policy document")
    
    # Metadata
    resource_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_scanned: Optional[datetime] = Field(default=None)


# ============================================================================
# AZURE SPECIALIZED TABLES
# ============================================================================

class AzureVirtualMachine(SQLModel, table=True):
    """Azure Virtual Machine"""
    __tablename__ = "azure_virtual_machines"
    __table_args__ = (
        Index("idx_azure_vm_account", "cloud_account_id"),
        Index("idx_azure_vm_id", "vm_id", unique=True),
        Index("idx_azure_vm_state", "state"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # VM identification
    vm_id: str = Field(max_length=255, unique=True)
    vm_name: str = Field(max_length=255)
    resource_group: str = Field(max_length=255)
    state: ResourceState = Field(default=ResourceState.UNKNOWN)
    
    # Location
    region: str = Field(max_length=100)
    
    # Configuration
    vm_size: str = Field(max_length=100)
    os_type: Optional[str] = Field(default=None, max_length=50)
    
    # Network
    primary_nic_id: Optional[str] = Field(default=None, max_length=255)
    
    # Metadata
    resource_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_scanned: Optional[datetime] = Field(default=None)


class AzureStorageAccount(SQLModel, table=True):
    """Azure Storage Account"""
    __tablename__ = "azure_storage_accounts"
    __table_args__ = (
        Index("idx_azure_storage_account", "cloud_account_id"),
        Index("idx_azure_storage_id", "storage_id", unique=True),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Storage account identification
    storage_id: str = Field(max_length=255, unique=True)
    storage_name: str = Field(max_length=255)
    resource_group: str = Field(max_length=255)
    
    # Location
    region: str = Field(max_length=100)
    
    # Configuration
    account_kind: str = Field(max_length=50)
    access_tier: str = Field(max_length=50)
    https_only: bool = Field(default=True)
    
    # Metadata
    resource_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_scanned: Optional[datetime] = Field(default=None)


# ============================================================================
# GCP SPECIALIZED TABLES
# ============================================================================

class GCPComputeInstance(SQLModel, table=True):
    """GCP Compute Engine Instance"""
    __tablename__ = "gcp_compute_instances"
    __table_args__ = (
        Index("idx_gcp_compute_account", "cloud_account_id"),
        Index("idx_gcp_compute_id", "instance_id", unique=True),
        Index("idx_gcp_compute_state", "state"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Instance identification
    instance_id: str = Field(max_length=255, unique=True)
    instance_name: str = Field(max_length=255)
    instance_type: str = Field(max_length=100)
    state: ResourceState = Field(default=ResourceState.UNKNOWN)
    
    # Location
    region: str = Field(max_length=100)
    zone: str = Field(max_length=100)
    
    # Network
    internal_ip: Optional[str] = Field(default=None, max_length=45)
    external_ip: Optional[str] = Field(default=None, max_length=45)
    
    # Configuration
    machine_type: str = Field(max_length=100)
    
    # Metadata
    resource_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_scanned: Optional[datetime] = Field(default=None)


class GCPCloudStorage(SQLModel, table=True):
    """GCP Cloud Storage Bucket"""
    __tablename__ = "gcp_cloud_storage"
    __table_args__ = (
        Index("idx_gcp_storage_account", "cloud_account_id"),
        Index("idx_gcp_storage_id", "bucket_id", unique=True),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Bucket identification
    bucket_id: str = Field(max_length=255, unique=True)
    bucket_name: str = Field(max_length=255)
    
    # Location
    region: str = Field(max_length=100)
    
    # Configuration
    storage_class: str = Field(max_length=50)
    versioning_enabled: bool = Field(default=False)
    
    # Metadata
    resource_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_scanned: Optional[datetime] = Field(default=None)
