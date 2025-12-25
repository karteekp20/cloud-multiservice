"""Pydantic Schemas for Inventory API Responses

Used for request/response validation and documentation.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


# Resource Schemas

class EC2InstanceResponse(BaseModel):
    """EC2 instance response schema"""
    id: int
    instance_id: str
    instance_name: Optional[str]
    instance_type: str
    state: str
    region: str
    availability_zone: str
    private_ip: Optional[str]
    public_ip: Optional[str]
    vpc_id: Optional[str]
    security_groups: List[str]
    launch_time: datetime
    tags: Dict[str, str]
    
    class Config:
        from_attributes = True


class S3BucketResponse(BaseModel):
    """S3 bucket response schema"""
    id: int
    bucket_name: str
    region: str
    creation_date: datetime
    encryption_enabled: bool
    encryption_algorithm: Optional[str]
    block_public_acls: bool
    block_public_policy: bool
    versioning_enabled: bool
    tags: Dict[str, str]
    
    class Config:
        from_attributes = True


class RDSInstanceResponse(BaseModel):
    """RDS instance response schema"""
    id: int
    db_instance_identifier: str
    engine: str
    engine_version: str
    db_instance_class: str
    state: str
    region: str
    allocated_storage: int
    encryption_enabled: bool
    publicly_accessible: bool
    multi_az_enabled: bool
    tags: Dict[str, str]
    
    class Config:
        from_attributes = True


class SecurityGroupResponse(BaseModel):
    """Security group response schema"""
    id: int
    group_id: str
    group_name: str
    region: str
    vpc_id: Optional[str]
    inbound_rules: List[Dict[str, Any]]
    outbound_rules: List[Dict[str, Any]]
    tags: Dict[str, str]
    
    class Config:
        from_attributes = True


# Vulnerability Schema

class VulnerabilityResponse(BaseModel):
    """Vulnerability response schema"""
    id: int
    resource_type: str
    resource_id: str
    resource_name: Optional[str]
    title: str
    description: str
    severity: str
    category: str
    remediation_status: str
    remediation_steps: Optional[str]
    remediation_effort: Optional[str]
    discovered_at: datetime
    remediated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# Inventory Summary

class InventorySummaryResponse(BaseModel):
    """Inventory summary response"""
    account_id: int
    resources: Dict[str, int] = Field(description="Resource counts by type")
    vulnerabilities: Dict[str, int] = Field(description="Vulnerability counts by severity")
    last_scan: Dict[str, Any]


class ResourceListResponse(BaseModel):
    """List of resources response"""
    count: int
    resources: Optional[List[Any]]
    buckets: Optional[List[S3BucketResponse]]
    instances: Optional[List[EC2InstanceResponse]]
    databases: Optional[List[RDSInstanceResponse]]


class VulnerabilityListResponse(BaseModel):
    """List of vulnerabilities response"""
    account_id: int
    summary: Dict[str, int]
    vulnerabilities: List[VulnerabilityResponse]
