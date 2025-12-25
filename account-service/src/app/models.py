"""Database Models for Multi-Cloud Account Management"""

from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum

from sqlmodel import SQLModel, Field, Column, JSON
from sqlalchemy import Index, func, String, Enum as SAEnum


class CloudProvider(str, Enum):
    """Supported cloud providers"""
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"


class OnboardingState(str, Enum):
    """Account onboarding states"""
    INITIATED = "initiated"
    PENDING_VERIFICATION = "pending_verification"
    VERIFIED = "verified"
    ACTIVE = "active"
    REVOKED = "revoked"
    FAILED = "failed"


class ResourceType(str, Enum):
    """Universal resource types across clouds"""
    # Compute
    COMPUTE_INSTANCE = "compute_instance"  # EC2, VM, GCE
    CONTAINER_CLUSTER = "container_cluster"  # EKS, AKS, GKE
    SERVERLESS_FUNCTION = "serverless_function"  # Lambda, Functions, Cloud Functions

    # Storage
    OBJECT_STORAGE = "object_storage"  # S3, Blob Storage, Cloud Storage
    S3_BUCKET = "s3_bucket"  # Alias for AWS S3
    BLOCK_STORAGE = "block_storage"  # EBS, Managed Disks, Persistent Disks
    DATABASE = "database"  # RDS, CosmosDB, Cloud SQL
    RDS_DATABASE = "rds_database"  # Alias for AWS RDS

    # Network
    VIRTUAL_NETWORK = "virtual_network"  # VPC, VNet, VPC
    VPC = "vpc"  # Alias for AWS VPC
    SECURITY_GROUP = "security_group"  # SG, NSG, Firewall Rules
    LOAD_BALANCER = "load_balancer"  # ELB, LB, Cloud LB

    # Identity
    IDENTITY_ROLE = "identity_role"  # IAM Role, Role, Custom Role
    IDENTITY_USER = "identity_user"  # IAM User, User
    SERVICE_PRINCIPAL = "service_principal"  # Service Account, Service Principal

    # Legacy aliases for backward compatibility
    EC2_INSTANCE = "ec2_instance"
    LAMBDA_FUNCTION = "lambda_function"
    IAM_ROLE = "iam_role"
    STORAGE_ACCOUNT = "storage_account"  # Azure


class CloudAccount(SQLModel, table=True):
    """
    Cloud account record (AWS, Azure, GCP).
    
    Flexible design to support multiple cloud providers with provider-specific configs.
    """
    __tablename__ = "cloud_accounts"
    __table_args__ = (
        Index("idx_cloud_accounts_provider_external_id", "provider", "external_account_id", unique=True),
        Index("idx_cloud_accounts_organization_id", "organization_id"),
        Index("idx_cloud_accounts_status", "onboarding_status"),
        Index("idx_cloud_accounts_created_at", "created_at"),
    )
    
    # Primary Key
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # Basic Info
    account_name: str = Field(index=True, min_length=1, max_length=255)
    account_identifier: str = Field(
        index=True, 
        min_length=1, 
        max_length=255,
        description="Customer-friendly unique identifier"
    )
    contact_email: str = Field(min_length=5, max_length=255)
    
    # Provider Info
    provider: CloudProvider = Field(index=True)
    external_account_id: str = Field(
        max_length=255,
        description="Cloud provider's account ID (AWS account number, Azure subscription ID, GCP project ID)"
    )
    
    # Organization/Tenant
    organization_id: Optional[str] = Field(default=None, index=True, max_length=255)
    organization_name: Optional[str] = Field(default=None, max_length=255)
    
    # Onboarding Status
    onboarding_status: OnboardingState = Field(default=OnboardingState.INITIATED, index=True)
    onboarding_token: str = Field(unique=True, max_length=255)
    external_id: Optional[str] = Field(
        default=None,
        max_length=255,
        description="External ID for assume role (AWS) or trust configuration"
    )
    
    # Credentials & Configuration (JSON for flexibility)
    provider_config: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Provider-specific config: AWS ARN, Azure subscription, GCP project, etc."
    )
    credentials_encrypted: Optional[str] = Field(
        default=None,
        max_length=2048,
        description="Encrypted credentials if needed"
    )
    
    # Verification Details
    role_arn: Optional[str] = Field(
        default=None,
        max_length=255,
        description="AWS IAM role ARN (AWS specific)"
    )
    subscription_id: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Azure subscription ID (Azure specific)"
    )
    project_id: Optional[str] = Field(
        default=None,
        max_length=255,
        description="GCP project ID (GCP specific)"
    )
    
    # Resource Discovery
    last_resource_sync: Optional[datetime] = Field(
        default=None,
        description="Last time resources were discovered"
    )
    resource_sync_status: str = Field(
        default="pending",
        max_length=50,
        description="Status of resource discovery: pending, syncing, completed, failed"
    )
    resources_count: int = Field(default=0)
    
    # Verification Timeout & Retry
    onboarding_initiated_at: Optional[datetime] = Field(
        default=None,
        description="Timestamp when onboarding was initiated (for timeout tracking)"
    )
    verification_timeout_status: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Status of verification timeout: 'pending', 'expired', 'completed'"
    )
    verification_attempt_count: int = Field(
        default=0,
        description="Number of verification attempts made"
    )
    max_verification_attempts: int = Field(
        default=5,
        description="Maximum number of verification attempts allowed"
    )
    
    # Audit Fields
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    verified_at: Optional[datetime] = Field(default=None)
    revoked_at: Optional[datetime] = Field(default=None)
    
    # Additional Fields
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Tags for organizing accounts"
    )
    is_active: bool = Field(default=True, index=True)
    notes: Optional[str] = Field(default=None, max_length=1000)


class OnboardingStatus(SQLModel, table=True):
    """
    Track onboarding progress and events.
    
    Maintains event history for audit and debugging.
    """
    __tablename__ = "onboarding_statuses"
    __table_args__ = (
        Index("idx_onboarding_statuses_account_id", "cloud_account_id"),
        Index("idx_onboarding_statuses_status", "status"),
        Index("idx_onboarding_statuses_created_at", "created_at"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # Reference to CloudAccount
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Status Info
    status: OnboardingState = Field(index=True)
    status_message: str = Field(max_length=1000)
    
    # Details (flexible for different providers)
    details: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Provider-specific status details"
    )
    
    # Error Information
    error_code: Optional[str] = Field(default=None, max_length=100)
    error_message: Optional[str] = Field(default=None, max_length=1000)
    error_details: Optional[Dict[str, Any]] = Field(
        default=None,
        sa_column=Column(JSON)
    )
    
    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class DiscoveredResource(SQLModel, table=True):
    """
    Cloud resources discovered during resource sync.
    
    Stores both metadata and provider-specific attributes.
    """
    __tablename__ = "discovered_resources"
    __table_args__ = (
        Index("idx_resources_account_id", "cloud_account_id"),
        Index("idx_resources_type", "resource_type"),
        Index("idx_resources_provider_resource_id", "cloud_account_id", "provider_resource_id", unique=True),
        Index("idx_resources_region", "cloud_account_id", "region"),
        Index("idx_resources_discovered_at", "discovered_at"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # Reference to CloudAccount
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Resource Identification
    provider: CloudProvider = Field(index=True)
    resource_type: ResourceType = Field(index=True)
    provider_resource_id: str = Field(
        max_length=500,
        description="Provider's unique resource ID (ARN for AWS, resource URI for Azure, etc.)"
    )
    resource_name: str = Field(max_length=500)
    
    # Location
    region: Optional[str] = Field(default=None, max_length=100, index=True)
    availability_zone: Optional[str] = Field(default=None, max_length=100)
    
    # Status
    state: str = Field(max_length=100, description="Resource state (running, stopped, etc.)")
    is_running: bool = Field(default=True, index=True)
    
    # Resource Details (flexible JSON for different resource types)
    resource_metadata: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Resource-specific metadata: instance type, size, labels, tags, etc."
    )
    
    # Cost & Usage (optional, can be synced separately)
    estimated_monthly_cost: Optional[float] = Field(default=None)
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow, index=True)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    last_synced_at: Optional[datetime] = Field(default=None)
    
    # Tags
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Resource tags from cloud provider"
    )


class AccountMetrics(SQLModel, table=True):
    """
    Account-level metrics and statistics.
    
    Updated periodically to track account activity and resource counts.
    """
    __tablename__ = "account_metrics"
    __table_args__ = (
        Index("idx_metrics_account_id", "cloud_account_id"),
        Index("idx_metrics_recorded_at", "recorded_at"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Resource Counts
    total_resources: int = Field(default=0)
    ec2_count: int = Field(default=0)
    rds_count: int = Field(default=0)
    s3_count: int = Field(default=0)
    lambda_count: int = Field(default=0)
    vpc_count: int = Field(default=0)
    
    # Azure specific
    storage_accounts_count: int = Field(default=0)
    compute_instances_count: int = Field(default=0)
    
    # GCP specific
    gcp_instances_count: int = Field(default=0)
    gcp_buckets_count: int = Field(default=0)
    
    # Aggregated Metrics
    total_estimated_cost: Optional[float] = Field(default=None)
    
    # Custom Metrics (flexible)
    custom_metrics: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Timing
    recorded_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class AuditLog(SQLModel, table=True):
    """
    Audit log for tracking all changes to cloud accounts.
    
    Maintains compliance and debugging information.
    """
    __tablename__ = "audit_logs"
    __table_args__ = (
        Index("idx_audit_account_id", "cloud_account_id"),
        Index("idx_audit_action", "action"),
        Index("idx_audit_created_at", "created_at"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    
    cloud_account_id: Optional[int] = Field(
        default=None,
        foreign_key="cloud_accounts.id",
        index=True
    )
    
    # Action Details
    action: str = Field(
        max_length=100,
        index=True,
        description="Action: create, update, verify, revoke, sync, etc."
    )
    resource_type: str = Field(max_length=100)
    
    # Changes
    changes: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="What changed: before/after values"
    )
    
    # Context
    performed_by: str = Field(max_length=255, description="User or system that performed action")
    ip_address: Optional[str] = Field(default=None, max_length=45)
    
    # Additional Info
    description: Optional[str] = Field(default=None, max_length=1000)
    
    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow, index=True)


class CloudResource(SQLModel, table=True):
    """
    Universal cloud resource model with JSONB storage.

    Replaces specialized tables:
    - s3_buckets → CloudResource(resource_type='s3_bucket')
    - ec2_instances → CloudResource(resource_type='compute_instance')
    - vpcs → CloudResource(resource_type='vpc')
    - rds_instances → CloudResource(resource_type='rds_database')

    All resource-specific fields stored in resource_config JSONB field.
    """
    __tablename__ = "cloud_resources"

    # Primary Key
    id: Optional[int] = Field(default=None, primary_key=True)

    # Relationships
    account_id: int = Field(
        foreign_key="cloud_accounts.id",
        index=True,
        description="Cloud account that owns this resource"
    )

    # Provider Information
    # Using str instead of Enum to avoid PostgreSQL enum type conflicts
    cloud_provider: str = Field(
        index=True,
        max_length=20,
        description="Cloud provider: aws, azure, or gcp"
    )
    resource_type: str = Field(
        index=True,
        max_length=50,
        description="Type of resource: ec2_instance, s3_bucket, vpc, etc."
    )

    # Resource Identification
    resource_id: str = Field(
        max_length=255,
        description="Provider-specific resource ID (e.g., i-1234567890abcdef0, bucket-name, vpc-12345678)"
    )
    resource_name: Optional[str] = Field(
        default=None,
        max_length=255,
        description="Human-readable resource name or tag"
    )
    resource_arn: Optional[str] = Field(
        default=None,
        max_length=500,
        description="AWS ARN or equivalent resource identifier"
    )

    # Location
    region: str = Field(
        max_length=50,
        index=True,
        description="Cloud region where resource is deployed"
    )
    availability_zone: Optional[str] = Field(
        default=None,
        max_length=100,
        description="Availability zone within region"
    )

    # State
    state: str = Field(
        max_length=50,
        index=True,
        description="Current state: running, stopped, available, etc."
    )

    # ====================
    # JSONB Storage for All Resource-Specific Data
    # ====================
    resource_config: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="""
        Full resource configuration as JSON. Examples:

        S3 Bucket:
        {
            "bucket_name": "my-bucket",
            "creation_date": "2025-01-01T00:00:00Z",
            "versioning_enabled": true,
            "encryption_enabled": true,
            "encryption_algorithm": "AES256",
            "public_access_blocked": true,
            "lifecycle_rules": {...}
        }

        EC2 Instance:
        {
            "instance_type": "t3.large",
            "ami_id": "ami-12345",
            "private_ip": "10.0.1.5",
            "public_ip": "54.123.45.67",
            "vpc_id": "vpc-12345",
            "security_groups": ["sg-12345", "sg-67890"],
            "launch_time": "2025-01-01T00:00:00Z"
        }

        VPC:
        {
            "cidr_block": "10.0.0.0/16",
            "dns_hostnames_enabled": true,
            "dns_support_enabled": true,
            "flow_logs_enabled": false
        }
        """
    )

    # Tags (separate from resource_config for easier querying)
    tags: Dict[str, str] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Resource tags as key-value pairs"
    )

    # Timestamps
    discovered_at: datetime = Field(
        default_factory=datetime.utcnow,
        description="When this resource was first discovered"
    )
    last_synced_at: Optional[datetime] = Field(
        default=None,
        description="Last successful inventory sync"
    )

    # Soft Delete
    is_deleted: bool = Field(
        default=False,
        index=True,
        description="Soft delete flag - resource no longer exists in cloud"
    )
    deleted_at: Optional[datetime] = Field(
        default=None,
        description="When resource was detected as deleted"
    )

    # Cost Tracking (optional)
    estimated_monthly_cost: Optional[float] = Field(
        default=None,
        description="Estimated monthly cost in USD"
    )

    # Compliance (optional)
    compliance_status: Optional[str] = Field(
        default=None,
        max_length=50,
        description="Compliance status: compliant, non_compliant, not_applicable"
    )

    # Table-level constraints and indexes
    __table_args__ = (
        # Unique constraint: one resource per account
        Index(
            "idx_resource_unique",
            "account_id",
            "cloud_provider",
            "resource_id",
            unique=True
        ),
        # Composite indexes for common queries
        Index("idx_resource_account_type", "account_id", "resource_type"),
        Index("idx_resource_provider_type", "cloud_provider", "resource_type"),
        Index("idx_resource_region_type", "region", "resource_type"),
        Index("idx_resource_state_type", "state", "resource_type"),
        # JSONB GIN indexes for fast JSON queries
        Index("idx_resource_config", "resource_config", postgresql_using="gin"),
        Index("idx_resource_tags", "tags", postgresql_using="gin"),
        # Soft delete index
        Index("idx_resource_deleted", "is_deleted", "deleted_at"),
    )


# Example usage in code:
"""
# Create S3 bucket resource
s3_bucket = CloudResource(
    account_id=2,
    cloud_provider=CloudProvider.AWS,
    resource_type=ResourceType.S3_BUCKET,
    resource_id="my-bucket-name",
    resource_name="my-bucket-name",
    region="us-east-1",
    state="active",
    resource_config={
        "creation_date": "2025-01-01T00:00:00Z",
        "versioning_enabled": True,
        "encryption_enabled": True,
        "encryption_algorithm": "AES256",
        "public_access_blocked": True
    },
    tags={"Environment": "production", "Owner": "team-a"}
)

# Query unencrypted S3 buckets
unencrypted = session.exec(
    select(CloudResource)
    .where(CloudResource.resource_type == ResourceType.S3_BUCKET)
    .where(CloudResource.resource_config["encryption_enabled"].as_string() == "false")
).all()

# Query EC2 instances with specific security group
instances = session.exec(
    select(CloudResource)
    .where(CloudResource.resource_type == ResourceType.COMPUTE_INSTANCE)
    .where(CloudResource.resource_config["security_groups"].as_string().contains("sg-12345"))
).all()

# Query by tags
prod_resources = session.exec(
    select(CloudResource)
    .where(CloudResource.tags["Environment"].as_string() == "production")
).all()
"""
