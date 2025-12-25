"""Request/Response schemas for Account Service"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class CloudProviderEnum(str, Enum):
    AWS = "aws"
    AZURE = "azure"
    GCP = "gcp"


class OnboardingStatusEnum(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


# ==================== AWS Schemas ====================

class AwsOnboardingRequest(BaseModel):
    """Request to start AWS account onboarding"""
    account_name: str = Field(..., min_length=1, max_length=100)
    account_identifier: str = Field(..., description="Email or identifier")
    contact_email: EmailStr
    aws_account_number: str = Field(..., regex=r"^\d{12}$", description="AWS Account ID")
    aws_role_name: str = Field(default="OnboardingServiceRole", description="Role name customer creates")
    external_id: Optional[str] = Field(None, description="Optional security feature")


class AwsOnboardingResponse(BaseModel):
    """Response with onboarding instructions"""
    status: str = "pending"
    account_id: str
    token: str
    
    # CloudFormation template for easy setup
    cloudformation_url: str
    cloudformation_template: str
    
    # Instructions
    instructions: str
    estimated_time_minutes: int = 5


class AwsResourceDiscoveryResponse(BaseModel):
    """Response with discovered resources"""
    account_id: str
    provider: str = "aws"
    resources_count: int
    
    ec2_instances: int
    s3_buckets: int
    rds_databases: int
    vpc_count: int
    subnets: int
    security_groups: int
    
    timestamp: datetime
    status: str


# ==================== Azure Schemas ====================

class AzureOnboardingRequest(BaseModel):
    """Request to start Azure account onboarding"""
    account_name: str = Field(..., min_length=1, max_length=100)
    account_identifier: str = Field(..., description="Email or identifier")
    contact_email: EmailStr
    azure_tenant_id: Optional[str] = None


class AzureOnboardingResponse(BaseModel):
    """Response with Azure OAuth flow"""
    status: str = "pending"
    account_id: str
    token: str
    
    # OAuth flow
    oauth_url: str
    scopes: list[str]
    instructions: str


# ==================== GCP Schemas ====================

class GcpOnboardingRequest(BaseModel):
    """Request to start GCP account onboarding"""
    account_name: str = Field(..., min_length=1, max_length=100)
    account_identifier: str = Field(..., description="Email or identifier")
    contact_email: EmailStr
    gcp_project_id: str = Field(..., description="GCP Project ID")


class GcpOnboardingResponse(BaseModel):
    """Response with GCP onboarding instructions"""
    status: str = "pending"
    account_id: str
    token: str
    
    # Service account setup
    service_account_email: Optional[str] = None
    gke_cluster_role: str
    instructions: str


# ==================== Generic Schemas ====================

class CloudAccountCreate(BaseModel):
    """Create a cloud account"""
    provider: CloudProviderEnum
    account_name: str
    account_identifier: str
    contact_email: EmailStr


class CloudAccountUpdate(BaseModel):
    """Update cloud account"""
    account_name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class CloudAccountResponse(BaseModel):
    """Cloud account response"""
    id: str
    provider: str
    status: str
    name: str
    account_identifier: str
    contact_email: str
    is_active: bool
    is_verified: bool
    created_at: datetime
    onboarded_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class CloudAccountListResponse(BaseModel):
    """List of cloud accounts"""
    total: int
    accounts: list[CloudAccountResponse]


class OnboardingStatusResponse(BaseModel):
    """Onboarding status check"""
    account_id: str
    status: str
    provider: str
    is_verified: bool
    message: str
    
    error_message: Optional[str] = None
    resources_count: Optional[int] = None
    discovered_at: Optional[datetime] = None


class DiscoveredResourceResponse(BaseModel):
    """Discovered resource"""
    resource_id: str
    resource_type: str
    resource_name: Optional[str] = None
    region: Optional[str] = None
    
    class Config:
        from_attributes = True


class DiscoveredResourceListResponse(BaseModel):
    """List of discovered resources"""
    account_id: str
    total: int
    by_type: Dict[str, int]
    resources: list[DiscoveredResourceResponse]
