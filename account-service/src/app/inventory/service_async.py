"""Async Inventory Service with Performance Optimizations

Handles resource discovery and vulnerability scanning with async/await patterns,
connection pooling, bulk inserts, and caching.
"""

import asyncio
from typing import Dict, Any, Optional, List
from datetime import datetime, UTC
from sqlmodel import Session
from concurrent.futures import ThreadPoolExecutor

from app.models import CloudAccount
from app.services.aws_auth_service import AwsAuthService
from app.inventory.resource_registry import ResourceRegistry
from app.inventory.models import (
    EC2Instance, S3Bucket, RDSInstance, SecurityGroup,
    ScanResult, ScanStatus
)
from app.inventory.repositories import (
    EC2Repository, S3Repository, RDSRepository, SecurityGroupRepository,
    VulnerabilityRepository, ScanResultRepository
)
from app.inventory.cache import get_inventory_cache, cached_async
from app.inventory.config import get_inventory_settings
from app.core.logging import get_logger


logger = get_logger(__name__)


class AsyncInventoryService:
    """
    Async inventory service with high-performance operations.
    
    Features:
    - Async/await throughout for concurrency
    - Connection pooling for AWS clients
    - Bulk insert operations
    - Query result caching
    - Concurrent resource discovery
    - Error resilience
    """
    
    def __init__(self, session: Session):
        """Initialize async inventory service"""
        self.session = session
        self.auth_service = AwsAuthService()
        self.registry = ResourceRegistry()
        self.settings = get_inventory_settings()
        
        # Initialize repositories
        self.ec2_repo = EC2Repository(session)
        self.s3_repo = S3Repository(session)
        self.rds_repo = RDSRepository(session)
        self.sg_repo = SecurityGroupRepository(session)
        self.vuln_repo = VulnerabilityRepository(session)
        self.scan_repo = ScanResultRepository(session)
        
        # Thread pool for blocking operations
        self.executor = ThreadPoolExecutor(
            max_workers=self.settings.max_concurrent_tasks,
            thread_name_prefix="inventory_"
        )
    
    async def discover_all_resources(
        self,
        account: CloudAccount,
        regions: Optional[List[str]] = None,
        resource_types: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Discover all resources in verified account (async, optimized).
        
        Args:
            account: Verified CloudAccount
            regions: Regions to scan
            resource_types: Resource types to scan
        
        Returns:
            Discovery summary with counts and errors
        """
        
        logger.info(
            "Starting async resource discovery",
            extra={"account_id": account.id}
        )
        
        # Create scan record
        scan = await self._create_scan_record(account)
        
        start_time = datetime.now(UTC)
        errors = []
        resource_counts = {}
        
        # Use provided or default regions
        regions = regions or self.settings.inventory_regions
        
        # Determine handlers to use
        handlers = self.registry.get_all_handlers()
        if resource_types:
            handlers = {k: v for k, v in handlers.items() if k in resource_types}
        
        # Discover resources concurrently
        discovery_tasks = [
            self._discover_resource_type(
                account, handler, resource_type, regions, errors, resource_counts
            )
            for resource_type, handler in handlers.items()
        ]
        
        # Run all discoveries concurrently
        await asyncio.gather(*discovery_tasks, return_exceptions=True)
        
        # Update scan result
        end_time = datetime.now(UTC)
        duration = int((end_time - start_time).total_seconds())
        total_resources = sum(resource_counts.values())
        
        scan.status = ScanStatus.COMPLETED
        scan.total_resources_scanned = total_resources
        scan.scan_completed_at = end_time
        scan.duration_seconds = duration
        scan.details = {
            'resource_counts': resource_counts,
            'errors': errors
        }
        
        # Save scan result in thread pool
        await self._save_async(scan)
        
        # Invalidate cache
        cache = await get_inventory_cache()
        await cache.delete(f"inventory_summary_{account.id}")
        
        logger.info(
            "Async resource discovery completed",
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
            'duration_seconds': duration,
            'errors': errors
        }
    
    async def _discover_resource_type(
        self,
        account: CloudAccount,
        handler,
        resource_type: str,
        regions: List[str],
        errors: list,
        resource_counts: dict
    ) -> None:
        """Discover single resource type concurrently"""
        
        try:
            logger.debug(
                f"Starting {resource_type} discovery",
                extra={"account_id": account.id}
            )
            
            # Run handler in thread pool (blocking I/O)
            resources = await asyncio.get_event_loop().run_in_executor(
                self.executor,
                lambda: asyncio.run(handler.discover(
                    account=account,
                    client=self.auth_service,
                    regions=regions
                ))
            )
            
            if not resources:
                resource_counts[resource_type] = 0
                return
            
            # Bulk save in thread pool
            await self._bulk_save_resources(resource_type, resources)
            resource_counts[resource_type] = len(resources)
            
            logger.info(
                f"Discovered {len(resources)} {resource_type} resources",
                extra={"account_id": account.id}
            )
        
        except Exception as e:
            error_msg = f"Failed to discover {resource_type}: {str(e)}"
            logger.error(
                error_msg,
                extra={"account_id": account.id},
                exc_info=True
            )
            errors.append({'resource_type': resource_type, 'error': str(e)})
            resource_counts[resource_type] = 0
    
    async def _bulk_save_resources(self, resource_type: str, resources: list) -> None:
        """Bulk save resources in batches"""
        
        # Process in batches
        batch_size = self.settings.BULK_INSERT_BATCH_SIZE
        
        for i in range(0, len(resources), batch_size):
            batch = resources[i:i + batch_size]
            
            # Save in thread pool
            await asyncio.get_event_loop().run_in_executor(
                self.executor,
                self._save_batch,
                resource_type,
                batch
            )
    
    def _save_batch(self, resource_type: str, batch: list) -> None:
        """Save batch of resources (blocking)"""
        
        try:
            if resource_type == 'ec2':
                instances = [EC2Instance(**r) for r in batch]
                self.ec2_repo.bulk_save(instances)
            
            elif resource_type == 's3':
                buckets = [S3Bucket(**r) for r in batch]
                self.s3_repo.bulk_save(buckets)
            
            elif resource_type == 'rds':
                databases = [RDSInstance(**r) for r in batch]
                self.rds_repo.bulk_save(databases)
            
            elif resource_type == 'security_group':
                sgs = [SecurityGroup(**r) for r in batch]
                self.sg_repo.bulk_save(sgs)
            
            logger.debug(f"Saved batch of {len(batch)} {resource_type} resources")
        
        except Exception as e:
            logger.error(f"Failed to save {resource_type} batch: {str(e)}", exc_info=True)
            raise
    
    async def _create_scan_record(self, account: CloudAccount) -> ScanResult:
        """Create scan record in thread pool"""
        
        scan = ScanResult(
            cloud_account_id=account.id,
            scan_type="full_scan",
            status=ScanStatus.SCANNING
        )
        
        return await self._save_async(scan)
    
    async def _save_async(self, obj) -> Any:
        """Save object in thread pool (async wrapper)"""
        
        return await asyncio.get_event_loop().run_in_executor(
            self.executor,
            lambda: self._save_sync(obj)
        )
    
    def _save_sync(self, obj) -> Any:
        """Synchronous save operation"""
        
        self.session.add(obj)
        self.session.commit()
        self.session.refresh(obj)
        return obj
    
    @cached_async(ttl_seconds=300)
    async def get_account_inventory(self, account_id: int) -> Dict[str, Any]:
        """
        Get inventory summary (cached).
        
        Cache TTL: 5 minutes
        """
        
        # Run in thread pool
        loop = asyncio.get_event_loop()
        
        ec2_count = await loop.run_in_executor(
            self.executor,
            lambda: len(self.ec2_repo.get_by_account(account_id))
        )
        
        s3_count = await loop.run_in_executor(
            self.executor,
            lambda: len(self.s3_repo.get_by_account(account_id))
        )
        
        rds_count = await loop.run_in_executor(
            self.executor,
            lambda: len(self.rds_repo.get_by_account(account_id))
        )
        
        sg_count = await loop.run_in_executor(
            self.executor,
            lambda: len(self.sg_repo.get_by_account(account_id))
        )
        
        vuln_summary = await loop.run_in_executor(
            self.executor,
            lambda: self.vuln_repo.summary(account_id)
        )
        
        latest_scan = await loop.run_in_executor(
            self.executor,
            lambda: self.scan_repo.get_latest(account_id)
        )
        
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
                'status': latest_scan.status.value if latest_scan else None,
                'total_scanned': latest_scan.total_resources_scanned if latest_scan else 0
            }
        }
    
    async def get_resource_details(
        self,
        resource_type: str,
        resource_id: int
    ) -> Optional[Dict[str, Any]]:
        """Get resource details with vulnerabilities"""
        
        loop = asyncio.get_event_loop()
        
        # Get resource in thread pool
        resource = await loop.run_in_executor(
            self.executor,
            self._get_resource,
            resource_type,
            resource_id
        )
        
        if not resource:
            return None
        
        # Get vulnerabilities
        resource_identifier = (
            getattr(resource, 'instance_id', None) or
            getattr(resource, 'bucket_name', None) or
            getattr(resource, 'db_instance_identifier', None) or
            getattr(resource, 'group_id', None)
        )
        
        vulnerabilities = await loop.run_in_executor(
            self.executor,
            lambda: self.vuln_repo.get_by_resource(resource_identifier)
        )
        
        return {
            'resource': resource.dict(),
            'vulnerabilities': [v.dict() for v in vulnerabilities]
        }
    
    def _get_resource(self, resource_type: str, resource_id: int):
        """Get resource synchronously"""
        
        if resource_type == 'ec2':
            return self.ec2_repo.get_by_id(resource_id)
        elif resource_type == 's3':
            return self.s3_repo.get_by_id(resource_id)
        elif resource_type == 'rds':
            return self.rds_repo.get_by_id(resource_id)
        elif resource_type == 'security_group':
            return self.sg_repo.get_by_id(resource_id)
        
        return None
    
    def __del__(self):
        """Cleanup executor"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=True)
