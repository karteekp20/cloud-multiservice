"""Discovered Resources Repository - Data Access Layer"""

from typing import List, Optional
from datetime import datetime, UTC

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DiscoveredResource, CloudProvider, ResourceType
from app.core.logging import get_logger

logger = get_logger(__name__)


class ResourceRepository:
    """Repository for DiscoveredResource CRUD operations"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, resource: DiscoveredResource) -> DiscoveredResource:
        """Create new discovered resource"""
        try:
            self.db.add(resource)
            await self.db.commit()
            await self.db.refresh(resource)
            return resource
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to create resource: {str(e)}", exc_info=True)
            raise
    
    async def create_batch(self, resources: List[DiscoveredResource]) -> List[DiscoveredResource]:
        """Create multiple resources in batch"""
        try:
            self.db.add_all(resources)
            await self.db.commit()
            
            # Refresh all resources
            for resource in resources:
                await self.db.refresh(resource)
            
            logger.info(f"Created {len(resources)} resources")
            return resources
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to create resources batch: {str(e)}", exc_info=True)
            raise
    
    async def get_by_id(self, resource_id: int) -> Optional[DiscoveredResource]:
        """Get resource by ID"""
        query = select(DiscoveredResource).where(DiscoveredResource.id == resource_id)
        result = await self.db.execute(query)
        return result.scalars().first()
    
    async def get_by_provider_id(
        self,
        cloud_account_id: int,
        provider_resource_id: str
    ) -> Optional[DiscoveredResource]:
        """Get resource by provider's resource ID (unique constraint)"""
        query = select(DiscoveredResource).where(
            and_(
                DiscoveredResource.cloud_account_id == cloud_account_id,
                DiscoveredResource.provider_resource_id == provider_resource_id
            )
        )
        result = await self.db.execute(query)
        return result.scalars().first()
    
    async def list_by_account(
        self,
        cloud_account_id: int,
        skip: int = 0,
        limit: int = 100,
        resource_type: Optional[ResourceType] = None,
        is_running: Optional[bool] = None,
        region: Optional[str] = None
    ) -> tuple[List[DiscoveredResource], int]:
        """List resources for an account with filters"""
        filters = [DiscoveredResource.cloud_account_id == cloud_account_id]
        
        if resource_type:
            filters.append(DiscoveredResource.resource_type == resource_type)
        if is_running is not None:
            filters.append(DiscoveredResource.is_running == is_running)
        if region:
            filters.append(DiscoveredResource.region == region)
        
        # Get total count
        count_query = select(func.count(DiscoveredResource.id)).where(and_(*filters))
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0
        
        # Get paginated results
        query = select(DiscoveredResource).where(and_(*filters)).offset(skip).limit(limit)
        result = await self.db.execute(query)
        resources = result.scalars().all()
        
        return list(resources), total
    
    async def list_by_type(
        self,
        cloud_account_id: int,
        resource_type: ResourceType,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[DiscoveredResource], int]:
        """List resources of specific type"""
        return await self.list_by_account(
            cloud_account_id=cloud_account_id,
            resource_type=resource_type,
            skip=skip,
            limit=limit
        )
    
    async def list_by_region(
        self,
        cloud_account_id: int,
        region: str,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[DiscoveredResource], int]:
        """List resources in specific region"""
        return await self.list_by_account(
            cloud_account_id=cloud_account_id,
            region=region,
            skip=skip,
            limit=limit
        )
    
    async def list_running(
        self,
        cloud_account_id: int,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[DiscoveredResource], int]:
        """List running resources"""
        return await self.list_by_account(
            cloud_account_id=cloud_account_id,
            is_running=True,
            skip=skip,
            limit=limit
        )
    
    async def update(self, resource_id: int, **kwargs) -> Optional[DiscoveredResource]:
        """Update resource fields"""
        try:
            query = select(DiscoveredResource).where(DiscoveredResource.id == resource_id)
            result = await self.db.execute(query)
            resource = result.scalars().first()
            
            if not resource:
                return None
            
            # Update fields
            for key, value in kwargs.items():
                if hasattr(resource, key):
                    setattr(resource, key, value)
            
            resource.last_updated = datetime.now(UTC)
            
            self.db.add(resource)
            await self.db.commit()
            await self.db.refresh(resource)
            
            return resource
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to update resource {resource_id}: {str(e)}", exc_info=True)
            raise
    
    async def delete(self, resource_id: int) -> bool:
        """Delete resource"""
        try:
            query = select(DiscoveredResource).where(DiscoveredResource.id == resource_id)
            result = await self.db.execute(query)
            resource = result.scalars().first()
            
            if not resource:
                return False
            
            await self.db.delete(resource)
            await self.db.commit()
            
            return True
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to delete resource {resource_id}: {str(e)}", exc_info=True)
            raise
    
    async def delete_by_account(self, cloud_account_id: int) -> int:
        """Delete all resources for an account"""
        try:
            query = select(DiscoveredResource).where(
                DiscoveredResource.cloud_account_id == cloud_account_id
            )
            result = await self.db.execute(query)
            resources = result.scalars().all()
            
            for resource in resources:
                await self.db.delete(resource)
            
            await self.db.commit()
            logger.info(f"Deleted {len(resources)} resources for account {cloud_account_id}")
            
            return len(resources)
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Failed to delete resources for account {cloud_account_id}: {str(e)}", exc_info=True)
            raise
    
    async def get_account_statistics(self, cloud_account_id: int) -> dict:
        """Get resource statistics for an account"""
        filters = [DiscoveredResource.cloud_account_id == cloud_account_id]
        
        # Count by type
        type_counts = {}
        for res_type in ResourceType:
            query = select(func.count(DiscoveredResource.id)).where(
                and_(
                    DiscoveredResource.resource_type == res_type,
                    *filters
                )
            )
            result = await self.db.execute(query)
            count = result.scalar() or 0
            if count > 0:
                type_counts[res_type.value] = count
        
        # Count by region
        region_query = select(DiscoveredResource.region, func.count(DiscoveredResource.id)).where(
            and_(*filters)
        ).group_by(DiscoveredResource.region)
        region_result = await self.db.execute(region_query)
        region_counts = {region: count for region, count in region_result.all() if region}
        
        # Running vs stopped
        running_query = select(func.count(DiscoveredResource.id)).where(
            and_(
                DiscoveredResource.is_running == True,
                *filters
            )
        )
        running_result = await self.db.execute(running_query)
        running_count = running_result.scalar() or 0
        
        stopped_query = select(func.count(DiscoveredResource.id)).where(
            and_(
                DiscoveredResource.is_running == False,
                *filters
            )
        )
        stopped_result = await self.db.execute(stopped_query)
        stopped_count = stopped_result.scalar() or 0
        
        # Total cost
        cost_query = select(func.sum(DiscoveredResource.estimated_monthly_cost)).where(
            and_(*filters)
        )
        cost_result = await self.db.execute(cost_query)
        total_cost = cost_result.scalar() or 0
        
        # Total
        total_query = select(func.count(DiscoveredResource.id)).where(and_(*filters))
        total_result = await self.db.execute(total_query)
        total = total_result.scalar() or 0
        
        return {
            "total_resources": total,
            "by_type": type_counts,
            "by_region": region_counts,
            "running": running_count,
            "stopped": stopped_count,
            "total_estimated_monthly_cost": float(total_cost) if total_cost else 0
        }
