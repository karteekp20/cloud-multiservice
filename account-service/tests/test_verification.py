"""Tests for Account Verification Flow"""

import pytest
import json
from datetime import datetime
from unittest.mock import Mock, AsyncMock, patch, MagicMock

from app.services.aws_onboarding_strategy import AwsOnboardingStrategy
from app.core.exceptions import VerificationError, RoleAssumptionError
from app.models import CloudAccount, OnboardingState


class TestVerificationFlow:
    """Test the complete verification flow"""

    @pytest.mark.asyncio
    async def test_verify_account_success(self):
        """Test successful account verification"""
        strategy = AwsOnboardingStrategy()
        
        # Mock the role assumption
        mock_credentials = {
            "access_key": "AKIAIOSFODNN7EXAMPLE",
            "secret_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "session_token": "AQoDYXdzEJr...",
            "expires_at": "2025-12-21T14:30:00Z",
            "role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole"
        }
        
        with patch.object(
            strategy, 
            '_assume_customer_role',
            return_value=mock_credentials
        ):
            with patch.object(
                strategy,
                'discover_resources',
                new_callable=AsyncMock,
                return_value={
                    "account_id": "123456789012",
                    "timestamp": "2025-12-21T10:30:00Z",
                    "ec2_instances": [
                        {
                            "instance_id": "i-1234567890abcdef0",
                            "instance_type": "t2.micro",
                            "state": "running"
                        }
                    ],
                    "s3_buckets": [
                        {"name": "my-bucket", "creation_date": "2025-01-01T00:00:00Z"}
                    ],
                    "rds_databases": [],
                    "vpcs": [
                        {"vpc_id": "vpc-12345678", "state": "available", "cidr_block": "10.0.0.0/16"}
                    ],
                    "summary": {
                        "total_ec2_instances": 1,
                        "total_s3_buckets": 1,
                        "total_rds_databases": 0,
                        "total_vpcs": 1,
                        "discovered_at": "2025-12-21T10:30:00Z"
                    }
                }
            ):
                with patch('app.services.aws_onboarding_strategy.async_session') as mock_session:
                    # Mock database session
                    mock_db_session = AsyncMock()
                    mock_execute = AsyncMock()
                    mock_result = AsyncMock()
                    
                    # Create a mock CloudAccount
                    mock_account = CloudAccount(
                        id=1,
                        account_name="Test Account",
                        account_identifier="test-001",
                        contact_email="test@example.com",
                        provider="aws",
                        external_account_id="123456789012",
                        onboarding_status=OnboardingState.INITIATED,
                        onboarding_token="token123",
                        external_id="ext-id-123"
                    )
                    
                    mock_result.scalar_one_or_none.return_value = mock_account
                    mock_execute.return_value = mock_result
                    mock_db_session.execute.return_value = mock_execute
                    mock_db_session.__aenter__.return_value = mock_db_session
                    mock_db_session.__aexit__.return_value = None
                    mock_session.return_value = mock_db_session
                    
                    # Call verify_account
                    response = await strategy.verify_account(
                        account_id="1",
                        aws_account_number="123456789012",
                        aws_role_arn="arn:aws:iam::123456789012:role/OnboardingServiceRole",
                        external_id="ext-id-123"
                    )
                    
                    # Assertions
                    assert response.status == "verified"
                    assert response.message == "AWS account successfully verified"
                    assert response.resources_discovered["total_ec2_instances"] == 1
                    assert response.resources_discovered["total_s3_buckets"] == 1

    @pytest.mark.asyncio
    async def test_verify_account_not_found(self):
        """Test verification when account not found in database"""
        strategy = AwsOnboardingStrategy()
        
        with patch('app.services.aws_onboarding_strategy.async_session') as mock_session:
            mock_db_session = AsyncMock()
            mock_execute = AsyncMock()
            mock_result = AsyncMock()
            
            # Return None (account not found)
            mock_result.scalar_one_or_none.return_value = None
            mock_execute.return_value = mock_result
            mock_db_session.execute.return_value = mock_execute
            mock_db_session.__aenter__.return_value = mock_db_session
            mock_db_session.__aexit__.return_value = None
            mock_session.return_value = mock_db_session
            
            with patch.object(
                strategy,
                '_assume_customer_role',
                return_value={"access_key": "key", "secret_key": "secret"}
            ):
                with patch.object(
                    strategy,
                    'discover_resources',
                    new_callable=AsyncMock,
                    return_value={"summary": {}}
                ):
                    with pytest.raises(VerificationError) as exc_info:
                        await strategy.verify_account(
                            account_id="999",
                            aws_account_number="123456789012",
                            aws_role_arn="arn:aws:iam::123456789012:role/OnboardingServiceRole"
                        )
                    
                    assert "not found in database" in str(exc_info.value)

    @pytest.mark.asyncio
    async def test_verify_account_role_assumption_fails(self):
        """Test verification when role assumption fails"""
        strategy = AwsOnboardingStrategy()
        
        with patch.object(
            strategy,
            '_assume_customer_role',
            side_effect=RoleAssumptionError(
                "123456789012",
                "arn:aws:iam::123456789012:role/OnboardingServiceRole",
                "User is not authorized to perform: sts:AssumeRole"
            )
        ):
            with pytest.raises(RoleAssumptionError):
                await strategy.verify_account(
                    account_id="1",
                    aws_account_number="123456789012",
                    aws_role_arn="arn:aws:iam::123456789012:role/OnboardingServiceRole"
                )

    @pytest.mark.asyncio
    async def test_verify_account_database_update_fails(self):
        """Test verification when database update fails"""
        strategy = AwsOnboardingStrategy()
        
        mock_credentials = {
            "access_key": "AKIAIOSFODNN7EXAMPLE",
            "secret_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY",
            "session_token": "AQoDYXdzEJr..."
        }
        
        with patch.object(
            strategy,
            '_assume_customer_role',
            return_value=mock_credentials
        ):
            with patch.object(
                strategy,
                'discover_resources',
                new_callable=AsyncMock,
                return_value={"summary": {}}
            ):
                with patch('app.services.aws_onboarding_strategy.async_session') as mock_session:
                    mock_db_session = AsyncMock()
                    mock_execute = AsyncMock()
                    mock_result = AsyncMock()
                    
                    mock_account = CloudAccount(
                        id=1,
                        account_name="Test Account",
                        account_identifier="test-001",
                        contact_email="test@example.com",
                        provider="aws",
                        external_account_id="123456789012",
                        onboarding_status=OnboardingState.INITIATED,
                        onboarding_token="token123",
                        external_id="ext-id-123"
                    )
                    
                    mock_result.scalar_one_or_none.return_value = mock_account
                    mock_execute.return_value = mock_result
                    mock_db_session.execute.return_value = mock_execute
                    
                    # Make commit raise an exception
                    mock_db_session.commit = AsyncMock(
                        side_effect=Exception("Database connection failed")
                    )
                    mock_db_session.rollback = AsyncMock()
                    mock_db_session.flush = AsyncMock()
                    
                    mock_db_session.__aenter__.return_value = mock_db_session
                    mock_db_session.__aexit__.return_value = None
                    mock_session.return_value = mock_db_session
                    
                    with pytest.raises(VerificationError) as exc_info:
                        await strategy.verify_account(
                            account_id="1",
                            aws_account_number="123456789012",
                            aws_role_arn="arn:aws:iam::123456789012:role/OnboardingServiceRole"
                        )
                    
                    assert "database update failed" in str(exc_info.value)
                    mock_db_session.rollback.assert_called_once()


class TestVerificationEndpoint:
    """Test the verification API endpoint"""

    @pytest.mark.asyncio
    async def test_verify_by_token_success(self, client):
        """Test verification endpoint with valid token"""
        # This would require a test database setup
        # Skipping for now as it requires full integration setup
        pass

    @pytest.mark.asyncio
    async def test_verify_by_token_not_found(self, client):
        """Test verification with invalid token"""
        response = client.post(
            "/api/v1/onboarding/aws/verify/invalid-token-12345",
            json={
                "aws_role_arn": "arn:aws:iam::123456789012:role/OnboardingServiceRole"
            }
        )
        
        assert response.status_code == 404
        assert "invalid or expired token" in response.json()["detail"].lower()

    @pytest.mark.asyncio
    async def test_verify_missing_role_arn(self, client):
        """Test verification with missing role ARN"""
        response = client.post(
            "/api/v1/onboarding/aws/verify/valid-token-12345",
            json={}
        )
        
        assert response.status_code == 400
        assert "aws_role_arn" in response.json()["detail"].lower()


class TestResourceDiscovery:
    """Test resource discovery during verification"""

    def test_discover_ec2_instances(self):
        """Test EC2 instance discovery"""
        strategy = AwsOnboardingStrategy()
        
        mock_ec2 = Mock()
        mock_ec2.describe_instances.return_value = {
            "Reservations": [
                {
                    "Instances": [
                        {
                            "InstanceId": "i-1234567890abcdef0",
                            "InstanceType": "t2.micro",
                            "State": {"Name": "running"},
                            "Placement": {"AvailabilityZone": "us-east-1a"},
                            "LaunchTime": datetime(2025, 1, 1),
                            "PrivateIpAddress": "10.0.0.1"
                        }
                    ]
                }
            ]
        }
        
        resources = {"ec2_instances": []}
        strategy._discover_ec2_instances(mock_ec2, resources, "123456789012")
        
        assert len(resources["ec2_instances"]) == 1
        assert resources["ec2_instances"][0]["instance_id"] == "i-1234567890abcdef0"

    def test_discover_s3_buckets(self):
        """Test S3 bucket discovery"""
        strategy = AwsOnboardingStrategy()
        
        mock_s3 = Mock()
        mock_s3.list_buckets.return_value = {
            "Buckets": [
                {"Name": "my-bucket-1", "CreationDate": datetime(2025, 1, 1)},
                {"Name": "my-bucket-2", "CreationDate": datetime(2025, 2, 1)}
            ]
        }
        
        resources = {"s3_buckets": []}
        strategy._discover_s3_buckets(mock_s3, resources, "123456789012")
        
        assert len(resources["s3_buckets"]) == 2
        assert resources["s3_buckets"][0]["name"] == "my-bucket-1"

    def test_discover_vpcs(self):
        """Test VPC discovery"""
        strategy = AwsOnboardingStrategy()
        
        mock_ec2 = Mock()
        mock_ec2.describe_vpcs.return_value = {
            "Vpcs": [
                {
                    "VpcId": "vpc-12345678",
                    "State": "available",
                    "CidrBlock": "10.0.0.0/16"
                }
            ]
        }
        
        resources = {"vpcs": []}
        strategy._discover_vpcs(mock_ec2, resources, "123456789012")
        
        assert len(resources["vpcs"]) == 1
        assert resources["vpcs"][0]["vpc_id"] == "vpc-12345678"
