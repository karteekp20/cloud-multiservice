"""Resource Persistence Service - Simplified JSONB Approach

This service handles saving discovered cloud resources to the unified
cloud_resources table with JSONB storage.

Replaces the complex type-specific persistence logic with a single pattern.
"""

from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.models import CloudResource
from app.core.logging import get_logger

# Import CloudProvider and ResourceType separately to avoid conflicts
from app.models import CloudProvider as CloudProviderModel
from app.models import ResourceType as ResourceTypeModel

logger = get_logger(__name__)


class ResourcePersistenceService:
    """
    Simplified resource persistence using JSONB.

    90% less code compared to type-specific approach!
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_resources(
        self,
        account_id: int,
        cloud_provider: CloudProviderModel,
        resources: Dict[str, List[Dict[str, Any]]]
    ) -> Dict[str, int]:
        """
        Save all discovered resources using a single unified pattern.

        Args:
            account_id: Cloud account ID
            cloud_provider: AWS, Azure, or GCP
            resources: Dict with keys like 's3_buckets', 'ec2_instances', etc.

        Returns:
            Dict with counts of saved resources by type
        """
        saved_counts = {
            "s3_buckets": 0,
            "ec2_instances": 0,
            "vpcs": 0,
            "rds_databases": 0,
            "subnets": 0,
            "security_groups": 0,
            "route_tables": 0,
            "internet_gateways": 0,
            "nat_gateways": 0,
            "iam_users": 0,
            "iam_roles": 0,
            "lambda_functions": 0,
            "sns_topics": 0,
            "sqs_queues": 0,
            "ecs_clusters": 0,
            "total_saved": 0
        }

        try:
            # S3 Buckets
            s3_buckets = resources.get("s3_buckets", [])
            saved_counts["s3_buckets"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type=ResourceTypeModel.S3_BUCKET.value,
                resources=s3_buckets,
                id_field="name",
                name_field="name"
            )

            # EC2 Instances
            ec2_instances = resources.get("ec2_instances", [])
            saved_counts["ec2_instances"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type=ResourceTypeModel.COMPUTE_INSTANCE.value,
                resources=ec2_instances,
                id_field="instance_id",
                name_field="instance_name"
            )

            # VPCs
            vpcs = resources.get("vpcs", [])
            saved_counts["vpcs"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type=ResourceTypeModel.VPC.value,
                resources=vpcs,
                id_field="vpc_id",
                name_field="vpc_name"
            )

            # RDS Databases
            rds_databases = resources.get("rds_databases", [])
            saved_counts["rds_databases"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type=ResourceTypeModel.RDS_DATABASE.value,
                resources=rds_databases,
                id_field="db_instance_identifier",
                name_field="db_name"
            )

            # Subnets
            subnets = resources.get("subnets", [])
            saved_counts["subnets"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="subnet",
                resources=subnets,
                id_field="subnet_id",
                name_field="subnet_name"
            )

            # Security Groups
            security_groups = resources.get("security_groups", [])
            saved_counts["security_groups"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="security_group",
                resources=security_groups,
                id_field="group_id",
                name_field="group_name"
            )

            # Route Tables
            route_tables = resources.get("route_tables", [])
            saved_counts["route_tables"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="route_table",
                resources=route_tables,
                id_field="route_table_id",
                name_field="route_table_name"
            )

            # Internet Gateways
            internet_gateways = resources.get("internet_gateways", [])
            saved_counts["internet_gateways"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="internet_gateway",
                resources=internet_gateways,
                id_field="internet_gateway_id",
                name_field="internet_gateway_name"
            )

            # NAT Gateways
            nat_gateways = resources.get("nat_gateways", [])
            saved_counts["nat_gateways"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="nat_gateway",
                resources=nat_gateways,
                id_field="nat_gateway_id",
                name_field="nat_gateway_name"
            )

            # IAM Users
            iam_users = resources.get("iam_users", [])
            saved_counts["iam_users"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="iam_user",
                resources=iam_users,
                id_field="user_name",
                name_field="user_name"
            )

            # IAM Roles
            iam_roles = resources.get("iam_roles", [])
            saved_counts["iam_roles"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="iam_role",
                resources=iam_roles,
                id_field="role_name",
                name_field="role_name"
            )

            # Lambda Functions
            lambda_functions = resources.get("lambda_functions", [])
            saved_counts["lambda_functions"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="lambda_function",
                resources=lambda_functions,
                id_field="function_name",
                name_field="function_name"
            )

            # SNS Topics
            sns_topics = resources.get("sns_topics", [])
            saved_counts["sns_topics"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="sns_topic",
                resources=sns_topics,
                id_field="topic_arn",
                name_field="topic_name"
            )

            # SQS Queues
            sqs_queues = resources.get("sqs_queues", [])
            saved_counts["sqs_queues"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="sqs_queue",
                resources=sqs_queues,
                id_field="queue_url",
                name_field="queue_name"
            )

            # ECS Clusters
            ecs_clusters = resources.get("ecs_clusters", [])
            saved_counts["ecs_clusters"] = await self._save_resource_type(
                account_id=account_id,
                cloud_provider=cloud_provider.value,
                resource_type="ecs_cluster",
                resources=ecs_clusters,
                id_field="cluster_name",
                name_field="cluster_name"
            )

            # Commit all changes
            await self.session.commit()

            # Calculate total
            saved_counts["total_saved"] = sum([
                saved_counts["s3_buckets"],
                saved_counts["ec2_instances"],
                saved_counts["vpcs"],
                saved_counts["rds_databases"],
                saved_counts["subnets"],
                saved_counts["security_groups"],
                saved_counts["route_tables"],
                saved_counts["internet_gateways"],
                saved_counts["nat_gateways"],
                saved_counts["iam_users"],
                saved_counts["iam_roles"],
                saved_counts["lambda_functions"],
                saved_counts["sns_topics"],
                saved_counts["sqs_queues"],
                saved_counts["ecs_clusters"]
            ])

            logger.info(
                f"Saved resources to database",
                extra={"saved_counts": saved_counts}
            )

            return saved_counts

        except Exception as e:
            logger.error(
                f"Error saving resources: {str(e)}",
                exc_info=True
            )
            await self.session.rollback()
            raise

    async def _save_resource_type(
        self,
        account_id: int,
        cloud_provider: str,  # Now accepts string instead of enum
        resource_type: str,  # Now accepts string instead of enum
        resources: List[Dict[str, Any]],
        id_field: str,
        name_field: str = None
    ) -> int:
        """
        Generic method to save any resource type.

        This single method replaces hundreds of lines of type-specific code!
        """
        if not resources:
            return 0

        saved_count = 0

        for resource_data in resources:
            try:
                resource_id = resource_data.get(id_field)
                if not resource_id:
                    logger.warning(f"Resource missing {id_field}, skipping")
                    continue

                # Extract common fields
                # Try to get name from multiple sources
                if name_field and resource_data.get(name_field):
                    resource_name = resource_data.get(name_field)
                elif resource_data.get("tags", {}).get("Name"):
                    # Try to get from AWS Name tag
                    resource_name = resource_data["tags"]["Name"]
                else:
                    # Fallback to resource ID
                    resource_name = resource_id

                region = resource_data.get("region", "us-east-1")
                state = self._normalize_state(resource_data.get("state", "unknown"))

                # Parse datetime fields if needed
                resource_config = self._prepare_resource_config(resource_data)

                # Check if resource already exists
                stmt = select(CloudResource).where(
                    CloudResource.account_id == account_id,
                    CloudResource.cloud_provider == cloud_provider,
                    CloudResource.resource_id == resource_id
                )
                result = await self.session.execute(stmt)
                existing_resource = result.scalar_one_or_none()

                if existing_resource:
                    # Update existing resource
                    existing_resource.state = state
                    existing_resource.resource_config = resource_config
                    existing_resource.last_synced_at = datetime.utcnow()
                    existing_resource.is_deleted = False  # Re-activate if it was soft-deleted
                    self.session.add(existing_resource)
                    logger.debug(f"Updated {resource_type}: {resource_id}")
                else:
                    # Create new resource
                    new_resource = CloudResource(
                        account_id=account_id,
                        cloud_provider=cloud_provider,
                        resource_type=resource_type,
                        resource_id=resource_id,
                        resource_name=resource_name,
                        region=region,
                        state=state,
                        resource_config=resource_config,
                        tags=resource_data.get("tags", {}),
                        discovered_at=datetime.utcnow(),
                        last_synced_at=datetime.utcnow()
                    )
                    self.session.add(new_resource)
                    logger.debug(f"Created {resource_type}: {resource_id}")

                saved_count += 1

            except Exception as e:
                logger.error(
                    f"Failed to save {resource_type} resource: {str(e)}",
                    exc_info=True
                )
                # Continue with next resource instead of failing entire batch
                continue

        return saved_count

    def _prepare_resource_config(self, resource_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepare resource configuration for JSONB storage.

        Converts datetime objects to strings, handles timezone issues.
        """
        config = resource_data.copy()

        # Convert datetime fields to ISO format strings
        for key, value in config.items():
            if isinstance(value, datetime):
                config[key] = value.isoformat()
            elif isinstance(value, str) and self._looks_like_datetime(value):
                # Parse and normalize datetime strings
                try:
                    from dateutil import parser
                    dt = parser.parse(value)
                    # Convert to timezone-naive UTC
                    if dt.tzinfo is not None:
                        dt = dt.replace(tzinfo=None)
                    config[key] = dt.isoformat()
                except:
                    pass  # Keep original value if parsing fails

        return config

    def _looks_like_datetime(self, value: str) -> bool:
        """Check if string looks like a datetime"""
        return (
            'T' in value and
            (':' in value or '+' in value or 'Z' in value)
        )

    def _normalize_state(self, state: str) -> str:
        """
        Normalize resource states across providers.

        AWS VPC: available → active
        AWS EC2: running → running
        Azure VM: running → running
        """
        state_mapping = {
            "available": "active",
            "pending": "pending",
            "running": "running",
            "stopped": "stopped",
            "terminated": "terminated",
            "failed": "failed"
        }

        return state_mapping.get(state.lower(), state)

    async def mark_missing_resources_as_deleted(
        self,
        account_id: int,
        discovered_resource_ids: List[str]
    ):
        """
        Soft-delete resources that no longer exist in the cloud.

        Compares discovered resources with existing database records.
        """
        try:
            # Get all existing resources for this account
            stmt = select(CloudResource).where(
                CloudResource.account_id == account_id,
                CloudResource.is_deleted == False
            )
            result = await self.session.execute(stmt)
            existing_resources = result.scalars().all()

            # Find resources that weren't discovered
            existing_ids = {r.resource_id for r in existing_resources}
            discovered_ids = set(discovered_resource_ids)
            missing_ids = existing_ids - discovered_ids

            if missing_ids:
                # Mark as deleted
                for resource in existing_resources:
                    if resource.resource_id in missing_ids:
                        resource.is_deleted = True
                        resource.deleted_at = datetime.utcnow()
                        self.session.add(resource)

                await self.session.commit()

                logger.info(
                    f"Marked {len(missing_ids)} resources as deleted",
                    extra={
                        "account_id": account_id,
                        "deleted_count": len(missing_ids)
                    }
                )

        except Exception as e:
            logger.error(
                f"Error marking missing resources as deleted: {str(e)}",
                exc_info=True
            )
