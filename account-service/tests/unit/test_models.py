"""Unit Tests for Database Models"""

import pytest
from datetime import datetime, UTC

from app.models import (
    CloudAccount,
    CloudProvider,
    OnboardingState,
    DiscoveredResource,
    ResourceType,
    OnboardingStatus,
    AccountMetrics,
    AuditLog,
)


class TestCloudProvider:
    """Tests for CloudProvider enum"""
    
    def test_supported_providers(self):
        """Test all supported providers"""
        assert CloudProvider.AWS.value == "aws"
        assert CloudProvider.AZURE.value == "azure"
        assert CloudProvider.GCP.value == "gcp"
    
    def test_provider_enum_membership(self):
        """Test provider enum membership"""
        assert CloudProvider.AWS in CloudProvider
        assert CloudProvider.AZURE in CloudProvider
        assert CloudProvider.GCP in CloudProvider


class TestOnboardingState:
    """Tests for OnboardingState enum"""
    
    def test_onboarding_states(self):
        """Test all onboarding states"""
        assert OnboardingState.INITIATED.value == "initiated"
        assert OnboardingState.PENDING_VERIFICATION.value == "pending_verification"
        assert OnboardingState.VERIFIED.value == "verified"
        assert OnboardingState.ACTIVE.value == "active"
        assert OnboardingState.REVOKED.value == "revoked"
        assert OnboardingState.FAILED.value == "failed"


class TestResourceType:
    """Tests for ResourceType enum"""
    
    def test_aws_resource_types(self):
        """Test AWS resource types"""
        assert ResourceType.EC2_INSTANCE.value == "ec2_instance"
        assert ResourceType.RDS_DATABASE.value == "rds_database"
        assert ResourceType.S3_BUCKET.value == "s3_bucket"
        assert ResourceType.LAMBDA_FUNCTION.value == "lambda_function"
        assert ResourceType.VPC.value == "vpc"
        assert ResourceType.IAM_ROLE.value == "iam_role"
    
    def test_azure_resource_types(self):
        """Test Azure resource types"""
        assert ResourceType.STORAGE_ACCOUNT.value == "storage_account"
    
    def test_gcp_resource_types(self):
        """Test GCP resource types"""
        assert ResourceType.COMPUTE_INSTANCE.value == "compute_instance"


class TestCloudAccountModel:
    """Tests for CloudAccount model"""
    
    def test_create_aws_account(self):
        """Test creating AWS account"""
        account = CloudAccount(
            account_name="Production AWS",
            account_identifier="prod-aws-001",
            contact_email="admin@company.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            onboarding_token="token-12345",
            external_id="external-id-123"
        )
        
        assert account.account_name == "Production AWS"
        assert account.provider == CloudProvider.AWS
        assert account.external_account_id == "123456789012"
        assert account.onboarding_status == OnboardingState.INITIATED
        assert account.is_active is True
    
    def test_create_azure_account(self):
        """Test creating Azure account"""
        account = CloudAccount(
            account_name="Production Azure",
            account_identifier="prod-azure-001",
            contact_email="admin@company.com",
            provider=CloudProvider.AZURE,
            external_account_id="subscription-id-123",
            onboarding_token="token-azure-123",
            subscription_id="subscription-id-123"
        )
        
        assert account.provider == CloudProvider.AZURE
        assert account.subscription_id == "subscription-id-123"
    
    def test_create_gcp_account(self):
        """Test creating GCP account"""
        account = CloudAccount(
            account_name="Production GCP",
            account_identifier="prod-gcp-001",
            contact_email="admin@company.com",
            provider=CloudProvider.GCP,
            external_account_id="project-id-123",
            onboarding_token="token-gcp-123",
            project_id="project-id-123"
        )
        
        assert account.provider == CloudProvider.GCP
        assert account.project_id == "project-id-123"
    
    def test_account_with_provider_config(self):
        """Test account with provider-specific config"""
        config = {
            "region": "us-east-1",
            "vpc_id": "vpc-12345",
            "cloudformation_url": "https://..."
        }
        
        account = CloudAccount(
            account_name="Test",
            account_identifier="test-1",
            contact_email="test@example.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            onboarding_token="token",
            provider_config=config
        )
        
        assert account.provider_config == config
        assert account.provider_config["region"] == "us-east-1"
    
    def test_account_with_tags(self):
        """Test account with tags"""
        tags = {
            "environment": "production",
            "team": "platform",
            "cost_center": "engineering"
        }
        
        account = CloudAccount(
            account_name="Test",
            account_identifier="test-1",
            contact_email="test@example.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            onboarding_token="token",
            tags=tags
        )
        
        assert account.tags == tags
        assert account.tags["environment"] == "production"
    
    def test_account_status_transitions(self):
        """Test account status can transition"""
        account = CloudAccount(
            account_name="Test",
            account_identifier="test-1",
            contact_email="test@example.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            onboarding_token="token"
        )
        
        # Initial state
        assert account.onboarding_status == OnboardingState.INITIATED
        
        # Transition to pending
        account.onboarding_status = OnboardingState.PENDING_VERIFICATION
        assert account.onboarding_status == OnboardingState.PENDING_VERIFICATION
        
        # Transition to verified
        account.onboarding_status = OnboardingState.VERIFIED
        assert account.onboarding_status == OnboardingState.VERIFIED
    
    def test_account_organization_info(self):
        """Test account organization information"""
        account = CloudAccount(
            account_name="Test",
            account_identifier="test-1",
            contact_email="test@example.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            onboarding_token="token",
            organization_id="org-123",
            organization_name="Acme Corp"
        )
        
        assert account.organization_id == "org-123"
        assert account.organization_name == "Acme Corp"
    
    def test_account_audit_fields(self):
        """Test account audit fields"""
        account = CloudAccount(
            account_name="Test",
            account_identifier="test-1",
            contact_email="test@example.com",
            provider=CloudProvider.AWS,
            external_account_id="123456789012",
            onboarding_token="token"
        )
        
        assert account.created_at is not None
        assert account.updated_at is not None
        assert account.verified_at is None
        assert account.revoked_at is None
        
        # Simulate verification
        account.verified_at = datetime.now(UTC)
        assert account.verified_at is not None


class TestDiscoveredResourceModel:
    """Tests for DiscoveredResource model"""
    
    def test_create_ec2_instance(self):
        """Test creating EC2 instance resource"""
        resource = DiscoveredResource(
            cloud_account_id=1,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-0123456789abcdef0",
            resource_name="web-server-01",
            region="us-east-1",
            availability_zone="us-east-1a",
            state="running",
            is_running=True,
            resource_metadata={
                "instance_type": "t3.medium",
                "key_name": "prod-key",
                "vpc_id": "vpc-123456"
            }
        )
        
        assert resource.resource_type == ResourceType.EC2_INSTANCE
        assert resource.state == "running"
        assert resource.is_running is True
        assert resource.resource_metadata["instance_type"] == "t3.medium"
    
    def test_create_rds_database(self):
        """Test creating RDS database resource"""
        resource = DiscoveredResource(
            cloud_account_id=1,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.RDS_DATABASE,
            provider_resource_id="mydb",
            resource_name="production-database",
            region="us-east-1",
            state="available",
            is_running=True,
            resource_metadata={
                "engine": "postgres",
                "engine_version": "14.2",
                "db_instance_class": "db.t3.medium",
                "allocated_storage": 100
            }
        )
        
        assert resource.resource_type == ResourceType.RDS_DATABASE
        assert resource.resource_metadata["engine"] == "postgres"
    
    def test_resource_with_cost(self):
        """Test resource with cost estimation"""
        resource = DiscoveredResource(
            cloud_account_id=1,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-12345",
            resource_name="instance",
            region="us-east-1",
            state="running",
            is_running=True,
            estimated_monthly_cost=45.50
        )
        
        assert resource.estimated_monthly_cost == 45.50
    
    def test_resource_with_tags(self):
        """Test resource with cloud provider tags"""
        tags = {
            "environment": "production",
            "team": "backend",
            "managed_by": "terraform"
        }
        
        resource = DiscoveredResource(
            cloud_account_id=1,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-12345",
            resource_name="instance",
            region="us-east-1",
            state="running",
            is_running=True,
            tags=tags
        )
        
        assert resource.tags == tags
    
    def test_stopped_resource(self):
        """Test stopped/inactive resource"""
        resource = DiscoveredResource(
            cloud_account_id=1,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-stopped",
            resource_name="stopped-instance",
            region="us-east-1",
            state="stopped",
            is_running=False
        )
        
        assert resource.is_running is False
        assert resource.state == "stopped"
    
    def test_resource_sync_tracking(self):
        """Test resource sync tracking fields"""
        resource = DiscoveredResource(
            cloud_account_id=1,
            provider=CloudProvider.AWS,
            resource_type=ResourceType.EC2_INSTANCE,
            provider_resource_id="i-12345",
            resource_name="instance",
            region="us-east-1",
            state="running",
            is_running=True
        )
        
        assert resource.discovered_at is not None
        assert resource.last_updated is not None
        assert resource.last_synced_at is None
        
        # Simulate sync
        resource.last_synced_at = datetime.now(UTC)
        assert resource.last_synced_at is not None


class TestOnboardingStatusModel:
    """Tests for OnboardingStatus model"""
    
    def test_create_onboarding_status(self):
        """Test creating onboarding status record"""
        status = OnboardingStatus(
            cloud_account_id=1,
            status=OnboardingState.INITIATED,
            status_message="Onboarding initiated successfully",
            details={"token_generated": True}
        )
        
        assert status.status == OnboardingState.INITIATED
        assert status.error_code is None
        assert status.error_message is None
    
    def test_onboarding_status_with_error(self):
        """Test onboarding status with error"""
        status = OnboardingStatus(
            cloud_account_id=1,
            status=OnboardingState.FAILED,
            status_message="Onboarding failed",
            error_code="AWS_ROLE_NOT_FOUND",
            error_message="The specified IAM role does not exist",
            error_details={
                "role_arn": "arn:aws:iam::123456789012:role/NonExistent",
                "error_type": "NoSuchEntity"
            }
        )
        
        assert status.status == OnboardingState.FAILED
        assert status.error_code == "AWS_ROLE_NOT_FOUND"
        assert status.error_details["error_type"] == "NoSuchEntity"


class TestAccountMetricsModel:
    """Tests for AccountMetrics model"""
    
    def test_create_account_metrics(self):
        """Test creating account metrics"""
        metrics = AccountMetrics(
            cloud_account_id=1,
            total_resources=15,
            ec2_count=5,
            rds_count=2,
            s3_count=3,
            lambda_count=5,
            total_estimated_cost=850.50
        )
        
        assert metrics.total_resources == 15
        assert metrics.ec2_count == 5
        assert metrics.total_estimated_cost == 850.50
    
    def test_account_metrics_with_custom_metrics(self):
        """Test account metrics with custom metrics"""
        custom = {
            "compliance_score": 95,
            "security_warnings": 2,
            "unused_resources": 3
        }
        
        metrics = AccountMetrics(
            cloud_account_id=1,
            total_resources=10,
            custom_metrics=custom
        )
        
        assert metrics.custom_metrics == custom


class TestAuditLogModel:
    """Tests for AuditLog model"""
    
    def test_create_audit_log(self):
        """Test creating audit log entry"""
        log = AuditLog(
            cloud_account_id=1,
            action="create",
            resource_type="CloudAccount",
            changes={
                "account_name": {"from": None, "to": "Test Account"},
                "provider": {"from": None, "to": "aws"}
            },
            performed_by="user@example.com"
        )
        
        assert log.action == "create"
        assert log.changes["account_name"]["to"] == "Test Account"
    
    def test_audit_log_with_ip_address(self):
        """Test audit log with IP address"""
        log = AuditLog(
            cloud_account_id=1,
            action="verify",
            resource_type="CloudAccount",
            changes={"status": {"from": "initiated", "to": "verified"}},
            performed_by="user@example.com",
            ip_address="192.168.1.100"
        )
        
        assert log.ip_address == "192.168.1.100"
    
    def test_audit_log_with_description(self):
        """Test audit log with description"""
        log = AuditLog(
            cloud_account_id=1,
            action="revoke",
            resource_type="CloudAccount",
            changes={"is_active": {"from": True, "to": False}},
            performed_by="admin@example.com",
            description="Account revoked due to security policy"
        )
        
        assert log.description == "Account revoked due to security policy"
