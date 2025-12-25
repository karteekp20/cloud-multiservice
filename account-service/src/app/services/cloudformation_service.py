"""CloudFormation Service - Auto-discovery of stack outputs"""

import boto3
from typing import Optional, Dict, Any

from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)


class CloudFormationService:
    """Service to query CloudFormation stacks and retrieve outputs"""
    
    def __init__(self):
        """Initialize CloudFormation client with service credentials"""
        region = settings.AWS_REGION or "us-east-1"
        self.cf_client = boto3.client("cloudformation", region_name=region)
    
    def get_stack_outputs(
        self,
        stack_name: str,
        aws_account_number: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get CloudFormation stack outputs (including Role ARN).
        
        Args:
            stack_name: Name of the CloudFormation stack
            aws_account_number: AWS account number for logging
        
        Returns:
            Dict with stack status and outputs, or None if not found
        """
        try:
            response = self.cf_client.describe_stacks(StackName=stack_name)
            
            if not response.get("Stacks"):
                logger.warning(
                    f"Stack not found: {stack_name}",
                    extra={"aws_account": aws_account_number}
                )
                return None
            
            stack = response["Stacks"][0]
            stack_status = stack.get("StackStatus")
            outputs = {}
            
            # Extract outputs
            for output in stack.get("Outputs", []):
                outputs[output["OutputKey"]] = output["OutputValue"]
            
            result = {
                "stack_name": stack_name,
                "status": stack_status,
                "outputs": outputs,
                "role_arn": outputs.get("RoleArn"),
                "is_complete": stack_status == "CREATE_COMPLETE",
                "is_failed": "FAILED" in stack_status
            }
            
            logger.info(
                f"Retrieved CloudFormation stack outputs",
                extra={
                    "stack_name": stack_name,
                    "status": stack_status,
                    "aws_account": aws_account_number
                }
            )
            
            return result
        
        except self.cf_client.exceptions.ClientError as e:
            if e.response["Error"]["Code"] == "ValidationError":
                logger.warning(
                    f"Stack not found or validation error: {stack_name}",
                    extra={"aws_account": aws_account_number}
                )
                return None
            
            logger.error(
                f"Failed to describe stack: {str(e)}",
                extra={"stack_name": stack_name},
                exc_info=True
            )
            return None
        
        except Exception as e:
            logger.error(
                f"Unexpected error querying CloudFormation: {str(e)}",
                exc_info=True
            )
            return None
    
    def check_stack_status(
        self,
        account_id: str,
        aws_account_number: str,
        stack_name: str = "OnboardingServiceRole"
    ) -> Dict[str, Any]:
        """
        Check if CloudFormation stack is ready and get outputs.
        
        Args:
            account_id: Internal account ID
            aws_account_number: AWS account number
            stack_name: Name of the stack to check
        
        Returns:
            Dict with status, outputs, and role_arn if available
        """
        stack_info = self.get_stack_outputs(stack_name, aws_account_number)
        
        if not stack_info:
            return {
                "account_id": account_id,
                "aws_account": aws_account_number,
                "status": "not_found",
                "message": f"Stack {stack_name} not found. Check if it was created.",
                "role_arn": None,
                "ready": False
            }
        
        return {
            "account_id": account_id,
            "aws_account": aws_account_number,
            "status": stack_info["status"],
            "outputs": stack_info["outputs"],
            "role_arn": stack_info["role_arn"],
            "ready": stack_info["is_complete"],
            "failed": stack_info["is_failed"],
            "message": self._get_status_message(stack_info)
        }
    
    def _get_status_message(self, stack_info: Dict[str, Any]) -> str:
        """Get human-readable status message"""
        status = stack_info["status"]
        
        messages = {
            "CREATE_IN_PROGRESS": "Stack creation in progress...",
            "CREATE_COMPLETE": "Stack created successfully!",
            "CREATE_FAILED": "Stack creation failed. Check CloudFormation console.",
            "DELETE_IN_PROGRESS": "Stack deletion in progress...",
            "DELETE_COMPLETE": "Stack has been deleted.",
            "DELETE_FAILED": "Stack deletion failed.",
            "UPDATE_IN_PROGRESS": "Stack update in progress...",
            "UPDATE_COMPLETE": "Stack updated successfully!",
            "UPDATE_FAILED": "Stack update failed.",
        }
        
        return messages.get(status, f"Stack status: {status}")
