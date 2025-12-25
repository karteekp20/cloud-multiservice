"""Inventory Service

Main orchestration service for resource discovery and inventory management.
Coordinates with resource handlers and repositories.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime, UTC
from sqlmodel import Session

from app.models import CloudAccount
from app.services.aws_auth_service import AwsAuthService
from app.inventory.resource_registry import ResourceRegistry
from app.inventory.models import (
    EC2Instance, S3Bucket, RDSInstance, SecurityGroup, IAMRole, VPC,
    ScanResult, ScanStatus
)
from app.inventory.repositories import (
    EC2Repository, S3Repository, RDSRepository, SecurityGroupRepository,
    VulnerabilityRepository, ScanResultRepository
)
from app.core.logging import get_logger


logger = get_logger(__name__)


class InventoryService:
    """
    Manages resource inventory discovery and storage.
    
    Coordinates between AWS auth, resource handlers, and database repositories.
    """
    
    def __init__(self, session: Session):
        """Initialize inventory service"""
        self.session = session
        self.auth_service = AwsAuthService()
        self.registry = ResourceRegistry()
        
        # Initialize repositories
        self.ec2_repo = EC2Repository(session)
        self.s3_repo = S3Repository(session)
        self.rds_repo = RDSRepository(session)
        self.sg_repo = SecurityGroupRepository(session)
        self.vuln_repo = VulnerabilityRepository(session)
        self.scan_repo = ScanResultRepository(session)
    
    async def discover_all_resources(
        self,
        account: CloudAccount,
        regions: Optional[List[str]] = None,
        resource_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Discover all resources in verified account.
        
        Args:
            account: Verified CloudAccount
            regions: Regions to scan (None = default regions)
            resource_types: Resource types to scan (None = all)
        
        Returns:
            Discovery summary
            {
                'account_id': int,
                'status': 'success'|'partial'|'failed',
                'resources_discovered': {
                    'ec2': count,
                    's3': count,
                    'rds': count,
                    ...
                },
                'errors': [],
                'scan_id': int
            }
        """
        
        logger.info(
            "Starting resource discovery",
            extra={
                "account_id": account.id,
                "account_name": account.account_name
            }
        )
        
        # Create scan record
        scan = ScanResult(
            cloud_account_id=account.id,
            scan_type="full_scan",
            status=ScanStatus.SCANNING
        )
        scan = self.scan_repo.save(scan)
        
        start_time = datetime.now(UTC)
        errors = []
        resource_counts = {}
        
        # Determine which handlers to use
        handlers = self.registry.get_all_handlers()
        if resource_types:
            handlers = {
                k: v for k, v in handlers.items()
                if k in resource_types
            }
        
        # Discover each resource type
        for resource_type, handler in handlers.items():
            try:
                logger.debug(
                    f"Discovering {resource_type} resources",
                    extra={"account_id": account.id}
                )
                
                # Call handler
                resources = await handler.discover(
                    account=account,
                    client=self.auth_service,
                    regions=regions
                )
                
                if not resources:
                    resource_counts[resource_type] = 0
                    continue
                
                # Save resources
                self._save_resources(resource_type, resources)
                resource_counts[resource_type] = len(resources)
                
                logger.info(
                    f"Discovered {len(resources)} {resource_type} resources",
                    extra={"account_id": account.id}
                )
            
            except Exception as e:
                error_msg = f"Failed to discover {resource_type}: {str(e)}"
                logger.error(error_msg, extra={"account_id": account.id}, exc_info=True)
                errors.append({
                    'resource_type': resource_type,
                    'error': str(e)
                })
                resource_counts[resource_type] = 0
        
        # Update scan result
        end_time = datetime.now(UTC)
        duration = (end_time - start_time).total_seconds()
        
        total_resources = sum(resource_counts.values())
        scan.status = ScanStatus.COMPLETED if not errors else ScanStatus.COMPLETED
        scan.total_resources_scanned = total_resources
        scan.scan_completed_at = end_time
        scan.duration_seconds = int(duration)
        scan.details = {
            'resource_counts': resource_counts,
            'errors': errors
        }
        
        self.scan_repo.save(scan)
        
        logger.info(
            "Resource discovery completed",
            extra={
                "account_id": account.id,
                "total_resources": total_resources,
                "duration_seconds": duration,
                "errors": len(errors)
            }
        )
        
        return {
            'account_id': account.id,
            'status': 'success' if not errors else 'partial',
            'resources_discovered': resource_counts,
            'total_resources': total_resources,
            'scan_id': scan.id,
            'duration_seconds': int(duration),
            'errors': errors
        }
    
    def _save_resources(self, resource_type: str, resources: list) -> None:
        """Save discovered resources to database"""
        
        if resource_type == 'ec2':
            ec2_instances = [EC2Instance(**r) for r in resources]
            self.ec2_repo.bulk_save(ec2_instances)
        
        elif resource_type == 's3':
            s3_buckets = [S3Bucket(**r) for r in resources]
            self.s3_repo.bulk_save(s3_buckets)
        
        elif resource_type == 'rds':
            rds_instances = [RDSInstance(**r) for r in resources]
            self.rds_repo.bulk_save(rds_instances)
        
        elif resource_type == 'security_group':
            sgs = [SecurityGroup(**r) for r in resources]
            self.sg_repo.bulk_save(sgs)
        
        elif resource_type == 'iam_role':
            roles = [IAMRole(**r) for r in resources]
            # TODO: Implement IAM role repository
            pass
        
        elif resource_type == 'vpc':
            vpcs = [VPC(**r) for r in resources]
            # TODO: Implement VPC repository
            pass
    
    def get_account_inventory(self, account_id: int) -> Dict[str, Any]:
        """Get current inventory summary for account"""
        
        ec2_count = len(self.ec2_repo.get_by_account(account_id))
        s3_count = len(self.s3_repo.get_by_account(account_id))
        rds_count = len(self.rds_repo.get_by_account(account_id))
        sg_count = len(self.sg_repo.get_by_account(account_id))
        
        vuln_summary = self.vuln_repo.summary(account_id)
        latest_scan = self.scan_repo.get_latest(account_id)
        
        return {
            'account_id': account_id,
            'resources': {
                'ec2_instances': ec2_count,
                's3_buckets': s3_count,
                'rds_databases': rds_count,
                'security_groups': sg_count
            },
            'vulnerabilities': vuln_summary,
            'last_scan': {
                'timestamp': latest_scan.scan_timestamp if latest_scan else None,
                'status': latest_scan.status if latest_scan else None,
                'total_scanned': latest_scan.total_resources_scanned if latest_scan else 0
            }
        }
    
    def get_resource_details(self, resource_type: str, resource_id: int) -> Optional[Dict[str, Any]]:
        """Get detailed information for a resource"""
        
        if resource_type == 'ec2':
            resource = self.ec2_repo.get_by_id(resource_id)
        elif resource_type == 's3':
            resource = self.s3_repo.get_by_id(resource_id)
        elif resource_type == 'rds':
            resource = self.rds_repo.get_by_id(resource_id)
        elif resource_type == 'security_group':
            resource = self.sg_repo.get_by_id(resource_id)
        else:
            return None
        
        if not resource:
            return None
        
        # Get associated vulnerabilities
        vulnerabilities = self.vuln_repo.get_by_resource(
            getattr(resource, 'instance_id', None) or
            getattr(resource, 'bucket_name', None) or
            getattr(resource, 'db_instance_identifier', None) or
            getattr(resource, 'group_id', None)
        )
        
        return {
            'resource': resource.dict(),
            'vulnerabilities': [v.dict() for v in vulnerabilities]
        }
