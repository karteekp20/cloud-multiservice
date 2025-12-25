"""Unit Tests for Cloud Onboarding Strategy"""

import pytest
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from datetime import datetime, UTC

from app.core.exceptions import (
    ConfigurationError,
    InvalidOnboardingParametersError,
    RoleAssumptionError,
    ResourceDiscoveryError,
    VerificationError
)
from app.core.enums import CloudProvider
from app.services.aws_onboarding_strategy import (
    AwsOnboardingStrategy,
    AwsOnboardingRequest
)
from app.services.onboarding_factory import OnboardingStrategyFactory


class TestAwsOnboardingStrategy:
    """Test AWS Onboarding Strategy"""
    
    @pytest.fixture
    def mock_settings(self):
        """Mock AWS settings"""
        with patch("app.services.aws_onboarding_strategy.settings") as mock:
            mock.AWS_ACCOUNT_ID = "123456789012"
            mock.AWS_REGION = "us-east-1"
            yield mock
    
    @pytest.fixture
    def aws_strategy(self, mock_settings):
        """Create AWS strategy instance with mocked boto3"""
        with patch("app.services.aws_onboarding_strategy.boto3.client") as mock_client:
            mock_client.return_value = MagicMock()
            strategy = AwsOnboardingStrategy()
            yield strategy
    
    def test_strategy_initialization_success(self, mock_settings):
        """Test successful strategy initialization"""
        with patch("app.services.aws_onboarding_strategy.boto3.client") as mock_client:
            mock_client.return_value = MagicMock()
            strategy = AwsOnboardingStrategy()
            
            assert strategy.get_provider_name() == "aws"
            assert strategy.sts_client is not None
    
    def test_strategy_initialization_missing_config(self):
        """Test initialization fails with missing AWS configuration"""
        with patch("app.services.aws_onboarding_strategy.settings") as mock_settings:
            mock_settings.AWS_ACCOUNT_ID = None
            mock_settings.AWS_REGION = "us-east-1"
            
            with pytest.raises(ConfigurationError) as exc_info:
                AwsOnboardingStrategy()
            
            assert exc_info.value.error_code == "CONFIG_ERROR"
            assert "AWS_ACCOUNT_ID" in str(exc_info.value.details)
    
    @pytest.mark.asyncio
    async def test_validate_configuration_success(self, aws_strategy):
        """Test successful configuration validation"""
        aws_strategy.sts_client.get_caller_identity = Mock(
            return_value={"Account": "123456789012"}
        )
        
        result = await aws_strategy.validate_configuration()
        
        assert result is True
        aws_strategy.sts_client.get_caller_identity.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_validate_configuration_failure(self, aws_strategy):
        """Test configuration validation failure"""
        aws_strategy.sts_client.get_caller_identity = Mock(
            side_effect=Exception("Invalid credentials")
        )
        
        with pytest.raises(ConfigurationError) as exc_info:
            await aws_strategy.validate_configuration()
        
        assert exc_info.value.error_code == "CONFIG_ERROR"
    
    @pytest.mark.asyncio
    async def test_initiate_onboarding_success(self, aws_strategy, mock_settings):
        """Test successful onboarding initiation"""
        request = AwsOnboardingRequest(
            account_name="Test Account",
            account_identifier="test-id",
            contact_email="test@example.com",
            aws_account_number="987654321098"
        )
        
        response = await aws_strategy.initiate_onboarding(request)
        
        assert response.status == "pending"
        assert response.account_id is not None
        assert hasattr(response, 'cloudformation_template') or 'cloudformation_template' in response.model_dump()
        assert hasattr(response, 'cloudformation_url') or 'cloudformation_url' in response.model_dump()
        assert hasattr(response, 'instructions') or 'instructions' in response.model_dump()
    
    @pytest.mark.asyncio
    async def test_initiate_onboarding_missing_parameters(self, aws_strategy):
        """Test onboarding with missing required parameters"""
        request = AwsOnboardingRequest(
            account_name="",  # Empty
            account_identifier="test-id",
            contact_email="test@example.com",
            aws_account_number="987654321098"
        )
        
        with pytest.raises(InvalidOnboardingParametersError) as exc_info:
            await aws_strategy.initiate_onboarding(request)
        
        assert exc_info.value.error_code == "INVALID_PARAMETERS"
    
    def test_assume_customer_role_success(self, aws_strategy):
        """Test successful role assumption"""
        mock_credentials = {
            "Credentials": {
                "AccessKeyId": "AKIAIOSFODNN7EXAMPLE",
                "SecretAccessKey": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
                "SessionToken": "token123",
                "Expiration": datetime.now(UTC)
            }
        }
        
        aws_strategy.sts_client.assume_role = Mock(return_value=mock_credentials)
        credentials = aws_strategy._assume_customer_role(
            customer_account_number="987654321098",
            role_name="OnboardingServiceRole",
            external_id="ext-id-123"
        )
        
        assert credentials["access_key"] == "AKIAIOSFODNN7EXAMPLE"
        assert credentials["secret_key"] == "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
        assert credentials["session_token"] == "token123"
    
    def test_assume_customer_role_failure(self, aws_strategy):
        """Test role assumption failure"""
        aws_strategy.sts_client.assume_role = Mock(
            side_effect=Exception("Access denied")
        )
        
        with pytest.raises(RoleAssumptionError) as exc_info:
            aws_strategy._assume_customer_role(
                customer_account_number="987654321098",
                role_name="OnboardingServiceRole"
            )
        
        assert exc_info.value.error_code == "ROLE_ASSUMPTION_FAILED"
        assert "987654321098" in str(exc_info.value.details)
    
    @pytest.mark.asyncio
    async def test_verify_account_success(self, aws_strategy):
        """Test successful account verification"""
        mock_credentials = {
            "Credentials": {
                "AccessKeyId": "AKIA123",
                "SecretAccessKey": "secret123",
                "SessionToken": "token123",
                "Expiration": datetime.now(UTC)
            }
        }
        
        aws_strategy.sts_client.assume_role = Mock(return_value=mock_credentials)
        
        with patch.object(aws_strategy, "discover_resources", new_callable=AsyncMock) as mock_discover:
            mock_discover.return_value = {
                "summary": {
                    "total_ec2_instances": 2,
                    "total_s3_buckets": 1
                }
            }
            
            response = await aws_strategy.verify_account(
                account_id="acc-123",
                aws_account_number="987654321098",
                aws_role_arn="arn:aws:iam::987654321098:role/OnboardingServiceRole",
                external_id="ext-id-123"
            )
            
            assert response.status == "verified"
            assert response.account_id == "acc-123"
    
    @pytest.mark.asyncio
    async def test_verify_account_failure(self, aws_strategy):
        """Test account verification failure"""
        aws_strategy.sts_client.assume_role = Mock(
            side_effect=Exception("Invalid role ARN")
        )
        
        with pytest.raises(RoleAssumptionError):
            await aws_strategy.verify_account(
                account_id="acc-123",
                aws_account_number="987654321098",
                aws_role_arn="arn:aws:iam::987654321098:role/InvalidRole"
            )
    
    @pytest.mark.asyncio
    async def test_discover_resources_success(self, aws_strategy):
        """Test successful resource discovery"""
        mock_credentials = {
            "access_key": "AKIA123",
            "secret_key": "secret123",
            "session_token": "token123",
            "expires_at": "2024-01-01T00:00:00"
        }
        
        with patch.object(aws_strategy, "_assume_customer_role", return_value=mock_credentials):
            with patch("app.services.aws_onboarding_strategy.boto3.client") as mock_boto:
                # Mock EC2 client
                mock_ec2 = MagicMock()
                mock_ec2.describe_instances.return_value = {"Reservations": []}
                mock_ec2.describe_vpcs.return_value = {"Vpcs": []}
                
                # Mock S3 client
                mock_s3 = MagicMock()
                mock_s3.list_buckets.return_value = {"Buckets": []}
                
                # Mock RDS client
                mock_rds = MagicMock()
                mock_rds.describe_db_instances.return_value = {"DBInstances": []}
                
                mock_boto.side_effect = [mock_ec2, mock_s3, mock_rds]
                
                resources = await aws_strategy.discover_resources(
                    account_id="acc-123",
                    aws_account_number="987654321098",
                    role_name="OnboardingServiceRole"
                )
                
                assert resources["account_id"] == "987654321098"
                assert "summary" in resources
                assert resources["summary"]["total_ec2_instances"] == 0
    
    def test_generate_cloudformation_url_with_s3_upload(self, aws_strategy, mock_settings):
        """Test CloudFormation URL generation with S3 template upload"""
        mock_settings.CF_TEMPLATE_BUCKET = "test-bucket"
        mock_settings.AWS_REGION = "us-east-1"
        
        # Mock S3 put_object
        aws_strategy.s3_client.put_object = Mock()
        
        template_json = '{"AWSTemplateFormatVersion": "2010-09-09"}'
        
        url = aws_strategy._generate_cloudformation_url(template_json)
        
        # Verify S3 put_object was called
        aws_strategy.s3_client.put_object.assert_called_once()
        call_args = aws_strategy.s3_client.put_object.call_args
        assert call_args.kwargs["Bucket"] == "test-bucket"
        assert "templates/" in call_args.kwargs["Key"]
        assert call_args.kwargs["Body"] == template_json
        
        # Verify URL format
        assert "https://console.aws.amazon.com/cloudformation" in url
        assert "region=us-east-1" in url
        assert "stackName=OnboardingServiceRole" in url
        assert "templateURL=" in url
        assert "test-bucket.s3.amazonaws.com" in url


class TestOnboardingStrategyFactory:
    """Test Onboarding Strategy Factory"""
    
    def test_factory_creates_aws_strategy(self):
        """Test factory creates AWS strategy"""
        OnboardingStrategyFactory.clear_cache()
        
        with patch("app.services.aws_onboarding_strategy.boto3.client"):
            strategy = OnboardingStrategyFactory.create_strategy("aws")
            
            assert strategy is not None
            assert strategy.get_provider_name() == "aws"
    
    def test_factory_caches_strategy_instance(self):
        """Test factory caches strategy instances"""
        OnboardingStrategyFactory.clear_cache()
        
        with patch("app.services.aws_onboarding_strategy.boto3.client"):
            strategy1 = OnboardingStrategyFactory.create_strategy("aws")
            strategy2 = OnboardingStrategyFactory.create_strategy("aws")
            
            assert strategy1 is strategy2  # Same instance
    
    def test_factory_rejects_unsupported_provider(self):
        """Test factory rejects unsupported provider"""
        from app.core.exceptions import ProviderNotSupportedError
        
        with pytest.raises(ProviderNotSupportedError) as exc_info:
            OnboardingStrategyFactory.create_strategy("unsupported")
        
        assert exc_info.value.error_code == "PROVIDER_NOT_SUPPORTED"
        assert "unsupported" in str(exc_info.value.message)
    
    def test_factory_get_supported_providers(self):
        """Test factory returns supported providers"""
        providers = OnboardingStrategyFactory.get_supported_providers()
        
        assert "aws" in providers
        assert isinstance(providers, list)
    
    def test_factory_register_new_strategy(self):
        """Test factory can register new strategy"""
        from app.services.base_onboarding_strategy import CloudOnboardingStrategy
        
        class MockStrategyClass(CloudOnboardingStrategy):
            async def validate_configuration(self):
                return True
            
            async def initiate_onboarding(self, request):
                pass
            
            async def verify_account(self, account_id, **kwargs):
                pass
            
            async def discover_resources(self, account_id, **kwargs):
                return {}
            
            async def revoke_access(self, account_id):
                return True
            
            def get_provider_name(self):
                return "mock"
        
        OnboardingStrategyFactory.register_strategy("mock", MockStrategyClass)
        
        providers = OnboardingStrategyFactory.get_supported_providers()
        assert "mock" in providers
