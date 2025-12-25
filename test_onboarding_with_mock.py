#!/usr/bin/env python3
"""Test onboarding endpoint with mocked S3"""

import asyncio
import json
import httpx
from unittest.mock import patch, MagicMock

async def test_onboarding():
    """Test AWS onboarding with mocked S3"""
    
    print("Testing AWS Onboarding with Mocked S3...")
    print("=" * 60)
    
    # Mock S3 responses
    with patch('boto3.client') as mock_client:
        # Create mock S3 client
        mock_s3 = MagicMock()
        mock_s3.put_object = MagicMock(return_value={})
        
        # Configure mock to return our S3 client
        def client_side_effect(service_name, *args, **kwargs):
            if service_name == 's3':
                return mock_s3
            else:
                # Return real client for other services
                from boto3 import client as real_client
                return real_client(service_name, *args, **kwargs)
        
        mock_client.side_effect = client_side_effect
        
        # Test the endpoint
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8001/api/v1/onboarding/aws/initiate",
                json={
                    "account_name": "Production AWS Account",
                    "account_identifier": "prod-aws-001",
                    "contact_email": "admin@company.com",
                    "aws_account_number": "028185488778",
                    "aws_role_name": "OnboardingServiceRole"
                }
            )
            
            print(f"Status: {response.status_code}")
            result = response.json()
            
            if response.status_code == 200:
                print("\n✓ SUCCESS!")
                print(f"Account ID: {result.get('account_id')}")
                print(f"Status: {result.get('status')}")
                print(f"Onboarding Token: {result.get('onboarding_token')[:32]}...")
                print(f"External ID: {result.get('external_id')[:32]}...")
                
                cf_url = result.get('cloudformation_url', '')
                if cf_url:
                    print(f"\n✓ CloudFormation URL Generated:")
                    print(f"  {cf_url[:100]}...")
                    
                    # Validate URL components
                    checks = [
                        ('CloudFormation console', 'console.aws.amazon.com' in cf_url),
                        ('Quick-create path', '#/stacks/quickcreate' in cf_url),
                        ('Stack name', 'stackName=OnboardingServiceRole' in cf_url),
                        ('Template URL param', 'templateURL=' in cf_url),
                        ('S3 bucket reference', 'cloud-account-onboarding-templates' in cf_url),
                    ]
                    
                    print("\n✓ URL Validation:")
                    for check_name, passed in checks:
                        status = "✓" if passed else "✗"
                        print(f"  {status} {check_name}")
            else:
                print("\n✗ FAILED!")
                print(json.dumps(result, indent=2))

if __name__ == "__main__":
    asyncio.run(test_onboarding())
