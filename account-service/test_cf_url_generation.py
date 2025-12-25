#!/usr/bin/env python3
"""
Test script to verify CloudFormation URL generation with S3 upload.
This ensures the onboarding flow generates valid AWS CloudFormation quick-create URLs.
"""

import asyncio
import json
from unittest.mock import patch, MagicMock
from app.services.aws_onboarding_strategy import AwsOnboardingStrategy, AwsOnboardingRequest


async def test_cf_url_generation():
    """Test CloudFormation URL generation with S3 template upload"""
    
    print("=" * 70)
    print("Testing CloudFormation URL Generation with S3 Upload")
    print("=" * 70)
    
    # Mock AWS settings
    with patch("app.services.aws_onboarding_strategy.settings") as mock_settings:
        mock_settings.AWS_ACCOUNT_ID = "123456789012"
        mock_settings.AWS_REGION = "us-east-1"
        mock_settings.CF_TEMPLATE_BUCKET = "cloud-account-onboarding-templates"
        
        # Mock boto3 clients
        with patch("app.services.aws_onboarding_strategy.boto3.client") as mock_client:
            # Create mock S3 client that tracks put_object calls
            mock_s3_client = MagicMock()
            mock_sts_client = MagicMock()
            mock_ec2_client = MagicMock()
            mock_rds_client = MagicMock()
            
            # Configure the mock to return our clients
            def client_factory(service_name, *args, **kwargs):
                if service_name == "s3":
                    return mock_s3_client
                elif service_name == "sts":
                    return mock_sts_client
                elif service_name == "ec2":
                    return mock_ec2_client
                elif service_name == "rds":
                    return mock_rds_client
                return MagicMock()
            
            mock_client.side_effect = client_factory
            
            # Create strategy
            strategy = AwsOnboardingStrategy()
            
            # Test 1: Check CloudFormation URL generation
            print("\n[TEST 1] Generating CloudFormation URL with S3 upload...")
            
            template_json = strategy._generate_cloudformation_template(
                external_id="test-external-id-12345",
                role_name="OnboardingServiceRole"
            )
            print(f"✓ Generated CloudFormation template ({len(template_json)} bytes)")
            
            # Generate the URL (which uploads to S3)
            cf_url = strategy._generate_cloudformation_url(template_json)
            
            # Verify S3 put_object was called
            assert mock_s3_client.put_object.called, "S3 put_object was not called"
            put_object_call = mock_s3_client.put_object.call_args
            
            print(f"✓ S3 put_object called with:")
            print(f"  - Bucket: {put_object_call.kwargs['Bucket']}")
            print(f"  - Key: {put_object_call.kwargs['Key']}")
            print(f"  - Content-Type: {put_object_call.kwargs['ContentType']}")
            
            # Verify URL format
            print(f"\n[TEST 2] Validating CloudFormation URL format...")
            print(f"✓ Generated URL: {cf_url[:100]}...")
            
            assert "https://console.aws.amazon.com/cloudformation" in cf_url
            print("✓ URL points to CloudFormation console")
            
            assert "region=us-east-1" in cf_url
            print("✓ URL includes region parameter")
            
            assert "stackName=OnboardingServiceRole" in cf_url
            print("✓ URL includes stack name")
            
            assert "templateURL=" in cf_url
            print("✓ URL includes templateURL parameter")
            
            assert "cloud-account-onboarding-templates.s3.amazonaws.com" in cf_url
            print("✓ URL points to S3 bucket")
            
            # The path may be URL-encoded, so check for both forms
            assert "templates" in cf_url or "%2Ftemplates" in cf_url
            print("✓ URL references templates directory in S3")
            
            # Test 3: Full onboarding flow
            print(f"\n[TEST 3] Testing full onboarding flow...")
            
            onboarding_request = AwsOnboardingRequest(
                account_name="Test Account",
                account_identifier="test-12345",
                contact_email="test@example.com",
                aws_account_number="987654321098",
                aws_role_name="OnboardingServiceRole"
            )
            
            # Mock the database operations
            with patch("app.core.database.async_session") as mock_session_class:
                mock_async_session = MagicMock()
                mock_session_class.return_value.__aenter__.return_value = mock_async_session
                mock_session_class.return_value.__aexit__.return_value = None
                
                # Mock the database operations
                async def mock_execute(*args, **kwargs):
                    mock_result = MagicMock()
                    mock_result.scalar_one_or_none.return_value = None
                    return mock_result
                
                mock_async_session.execute = mock_execute
                
                async def mock_flush():
                    pass
                
                async def mock_commit():
                    pass
                
                mock_async_session.flush = mock_flush
                mock_async_session.commit = mock_commit
                
                response = await strategy.initiate_onboarding(onboarding_request)
                
                print(f"✓ Onboarding initiated")
                print(f"  - Account ID: {response.account_id}")
                print(f"  - Status: {response.status}")
                print(f"  - Onboarding Token: {response.onboarding_token[:16]}...")
                print(f"  - External ID: {response.external_id[:16]}...")
                
                assert response.status == "pending"
                assert response.cloudformation_url is not None
                assert "console.aws.amazon.com" in response.cloudformation_url
                
                print(f"✓ CloudFormation URL included in response")
                print(f"  - URL: {response.cloudformation_url[:100]}...")
    
    print("\n" + "=" * 70)
    print("ALL TESTS PASSED ✓")
    print("=" * 70)
    print("\nSummary:")
    print("- CloudFormation templates are uploaded to S3")
    print("- Quick-create URLs are generated with templateURL parameter")
    print("- Full onboarding flow includes proper URL generation")
    print("\nThe onboarding flow is ready for AWS CloudFormation deployment!")


if __name__ == "__main__":
    asyncio.run(test_cf_url_generation())
