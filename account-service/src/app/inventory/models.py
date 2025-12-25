"""Extended Resource Models with Metadata and Relations

Extends the base DiscoveredResource model with specific resource types
and their relationships.
"""

from datetime import datetime
from typing import Optional, Dict, Any, List
from enum import Enum

from sqlmodel import SQLModel, Field, Column, JSON, Relationship, ForeignKey
from sqlalchemy import Index


class ResourceState(str, Enum):
    """Resource state enumeration"""
    RUNNING = "running"
    STOPPED = "stopped"
    PENDING = "pending"
    TERMINATED = "terminated"
    FAILED = "failed"
    UNKNOWN = "unknown"


class VulnerabilitySeverity(str, Enum):
    """Vulnerability severity levels"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class ScanStatus(str, Enum):
    """Vulnerability scan status"""
    PENDING = "pending"
    SCANNING = "scanning"
    COMPLETED = "completed"
    FAILED = "failed"


# Note: EC2Instance and S3Bucket are now defined in models_multicloud.py
# Import them here for backward compatibility if needed
from app.inventory.models_multicloud import EC2Instance, S3Bucket  # noqa: F401, E402


class RDSInstance(SQLModel, table=True):
    """RDS Database instance details"""
    __tablename__ = "rds_instances"
    __table_args__ = (
        Index("idx_rds_account_id", "cloud_account_id"),
        Index("idx_rds_db_id", "db_instance_identifier", unique=True),
        Index("idx_rds_engine", "engine"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Database Info
    db_instance_identifier: str = Field(max_length=255, unique=True)
    engine: str = Field(max_length=50)
    engine_version: str = Field(max_length=50)
    db_instance_class: str = Field(max_length=100)
    state: ResourceState = Field(default=ResourceState.UNKNOWN)
    
    # Deployment
    region: str = Field(max_length=50)
    availability_zone: str = Field(max_length=100)
    multi_az_enabled: bool = Field(default=False)
    
    # Access
    endpoint_address: Optional[str] = Field(default=None, max_length=255)
    endpoint_port: Optional[int] = Field(default=None)
    publicly_accessible: bool = Field(default=False)
    
    # Storage
    allocated_storage: int = Field(description="GiB")
    storage_type: Optional[str] = Field(default=None, max_length=50)
    iops: Optional[int] = Field(default=None)
    
    # Security
    encryption_enabled: bool = Field(default=False)
    encryption_kms_key_id: Optional[str] = Field(default=None, max_length=255)
    ca_certificate_identifier: Optional[str] = Field(default=None, max_length=100)
    security_groups: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON)
    )
    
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


class SecurityGroup(SQLModel, table=True):
    """Security Group resource details"""
    __tablename__ = "security_groups"
    __table_args__ = (
        Index("idx_sg_account_region", "cloud_account_id", "region"),
        Index("idx_sg_id", "group_id", unique=True),
        Index("idx_sg_vpc", "vpc_id"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Group Info
    group_id: str = Field(max_length=50, unique=True)
    group_name: str = Field(max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    
    # Location
    region: str = Field(max_length=50)
    vpc_id: Optional[str] = Field(default=None, max_length=50, index=True)
    
    # Rules (stored as JSON for flexibility)
    inbound_rules: List[Dict[str, Any]] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Inbound security group rules"
    )
    outbound_rules: List[Dict[str, Any]] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="Outbound security group rules"
    )
    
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


class IAMRole(SQLModel, table=True):
    """IAM Role resource details"""
    __tablename__ = "iam_roles"
    __table_args__ = (
        Index("idx_iam_account_id", "cloud_account_id"),
        Index("idx_iam_role_id", "role_id", unique=True),
        Index("idx_iam_role_name", "role_name"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Role Info
    role_id: str = Field(max_length=50, unique=True)
    role_name: str = Field(max_length=255)
    role_arn: str = Field(max_length=255)
    description: Optional[str] = Field(default=None, max_length=1000)
    
    # Trust
    trust_policy: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="AssumeRolePolicyDocument"
    )
    
    # Permissions
    attached_policies: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON),
        description="ARNs of attached managed policies"
    )
    inline_policies: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Inline policy documents"
    )
    
    # Metadata
    create_date: datetime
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


class VPC(SQLModel, table=True):
    """VPC resource details"""
    __tablename__ = "vpcs"
    __table_args__ = (
        Index("idx_vpc_account_id", "cloud_account_id"),
        Index("idx_vpc_id", "vpc_id", unique=True),
        Index("idx_vpc_region", "region"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # VPC Info
    vpc_id: str = Field(max_length=50, unique=True)
    state: ResourceState = Field(default=ResourceState.UNKNOWN)
    cidr_block: str = Field(max_length=50)
    secondary_cidr_blocks: List[str] = Field(
        default_factory=list,
        sa_column=Column(JSON)
    )
    
    # Location
    region: str = Field(max_length=50)
    
    # DNS
    dns_hostnames_enabled: bool = Field(default=False)
    dns_support_enabled: bool = Field(default=False)
    
    # Flow Logs
    flow_logs_enabled: bool = Field(default=False)
    flow_logs_status: Optional[str] = Field(default=None, max_length=50)
    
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


class ResourceVulnerability(SQLModel, table=True):
    """Vulnerability findings for resources"""
    __tablename__ = "resource_vulnerabilities"
    __table_args__ = (
        Index("idx_vuln_account_id", "cloud_account_id"),
        Index("idx_vuln_resource_type", "resource_type"),
        Index("idx_vuln_severity", "severity"),
        Index("idx_vuln_status", "remediation_status"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Resource Reference
    resource_type: str = Field(max_length=50, description="ec2, s3, rds, sg, iam_role, etc.")
    resource_id: str = Field(max_length=255, description="Resource identifier")
    resource_name: Optional[str] = Field(default=None, max_length=255)
    
    # Vulnerability Details
    vulnerability_id: str = Field(max_length=100)
    title: str = Field(max_length=500)
    description: str
    severity: VulnerabilitySeverity = Field(default=VulnerabilitySeverity.MEDIUM)
    
    # Classification
    category: str = Field(max_length=100, description="e.g., security, compliance, cost")
    rule_id: Optional[str] = Field(default=None, max_length=100)
    source: str = Field(max_length=100, description="e.g., aws_config, prowler, custom")
    
    # Details
    details: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON),
        description="Provider-specific details"
    )
    
    # Remediation
    remediation_status: str = Field(
        default="open",
        max_length=50,
        description="open, in_progress, resolved, wont_fix"
    )
    remediation_steps: Optional[str] = Field(default=None, description="How to fix")
    remediation_effort: Optional[str] = Field(
        default=None,
        max_length=50,
        description="low, medium, high"
    )
    
    # Audit
    discovered_at: datetime = Field(default_factory=datetime.utcnow)
    last_updated: datetime = Field(default_factory=datetime.utcnow)
    remediated_at: Optional[datetime] = Field(default=None)


class ScanResult(SQLModel, table=True):
    """Vulnerability scan results history"""
    __tablename__ = "scan_results"
    __table_args__ = (
        Index("idx_scan_account_id", "cloud_account_id"),
        Index("idx_scan_status", "status"),
        Index("idx_scan_timestamp", "scan_timestamp"),
    )
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cloud_account_id: int = Field(foreign_key="cloud_accounts.id", index=True)
    
    # Scan Info
    scan_type: str = Field(max_length=100, description="e.g., full_scan, ec2_scan, security_groups_scan")
    status: ScanStatus = Field(default=ScanStatus.PENDING)
    
    # Results Summary
    total_resources_scanned: int = Field(default=0)
    vulnerabilities_found: int = Field(default=0)
    critical_count: int = Field(default=0)
    high_count: int = Field(default=0)
    medium_count: int = Field(default=0)
    low_count: int = Field(default=0)
    
    # Details
    details: Dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON)
    )
    
    # Error Handling
    error_message: Optional[str] = Field(default=None)
    
    # Timing
    scan_timestamp: datetime = Field(default_factory=datetime.utcnow, index=True)
    scan_completed_at: Optional[datetime] = Field(default=None)
    duration_seconds: Optional[int] = Field(default=None)
