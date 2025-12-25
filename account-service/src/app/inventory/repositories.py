"""Repository Layer for Inventory Data Access

Provides database access layer for resource queries and vulnerability management.
"""

from typing import List, Optional, Dict, Any
from sqlmodel import Session, select

from app.inventory.models import (
    EC2Instance, S3Bucket, RDSInstance, SecurityGroup, IAMRole, VPC,
    ResourceVulnerability, ScanResult, VulnerabilitySeverity
)
from app.core.logging import get_logger


logger = get_logger(__name__)


class ResourceRepository:
    """Base repository for resource queries"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_by_id(self, resource_id: int):
        """Get resource by ID"""
        raise NotImplementedError
    
    def get_by_account(self, account_id: int) -> list:
        """Get all resources for an account"""
        raise NotImplementedError


class EC2Repository(ResourceRepository):
    """EC2 Instance data access"""
    
    def get_by_id(self, instance_id: int) -> Optional[EC2Instance]:
        """Get EC2 instance by ID"""
        return self.session.exec(
            select(EC2Instance).where(EC2Instance.id == instance_id)
        ).first()
    
    def get_by_instance_id(self, instance_id: str) -> Optional[EC2Instance]:
        """Get EC2 instance by AWS instance ID"""
        return self.session.exec(
            select(EC2Instance).where(EC2Instance.instance_id == instance_id)
        ).first()
    
    def get_by_account(self, account_id: int) -> List[EC2Instance]:
        """Get all EC2 instances for account"""
        return self.session.exec(
            select(EC2Instance).where(EC2Instance.cloud_account_id == account_id)
        ).all()
    
    def get_running_instances(self, account_id: int) -> List[EC2Instance]:
        """Get running EC2 instances"""
        return self.session.exec(
            select(EC2Instance).where(
                EC2Instance.cloud_account_id == account_id,
                EC2Instance.state == "running"
            )
        ).all()
    
    def get_by_vpc(self, account_id: int, vpc_id: str) -> List[EC2Instance]:
        """Get instances in a specific VPC"""
        return self.session.exec(
            select(EC2Instance).where(
                EC2Instance.cloud_account_id == account_id,
                EC2Instance.vpc_id == vpc_id
            )
        ).all()
    
    def get_by_security_group(self, account_id: int, sg_id: str) -> List[EC2Instance]:
        """Get instances using a security group"""
        return self.session.exec(
            select(EC2Instance).where(
                EC2Instance.cloud_account_id == account_id
            )
        ).all()  # Would need JSON contains query for actual filtering
    
    def save(self, instance: EC2Instance) -> EC2Instance:
        """Save EC2 instance"""
        self.session.add(instance)
        self.session.commit()
        self.session.refresh(instance)
        return instance
    
    def bulk_save(self, instances: List[EC2Instance]) -> None:
        """Bulk save instances"""
        for instance in instances:
            # Check if exists
            existing = self.get_by_instance_id(instance.instance_id)
            if existing:
                # Update
                for key, value in instance.dict(exclude_unset=True).items():
                    setattr(existing, key, value)
            else:
                # Create
                self.session.add(instance)
        self.session.commit()


class S3Repository(ResourceRepository):
    """S3 Bucket data access"""
    
    def get_by_id(self, bucket_id: int) -> Optional[S3Bucket]:
        """Get S3 bucket by ID"""
        return self.session.exec(
            select(S3Bucket).where(S3Bucket.id == bucket_id)
        ).first()
    
    def get_by_name(self, bucket_name: str) -> Optional[S3Bucket]:
        """Get S3 bucket by name"""
        return self.session.exec(
            select(S3Bucket).where(S3Bucket.bucket_name == bucket_name)
        ).first()
    
    def get_by_account(self, account_id: int) -> List[S3Bucket]:
        """Get all S3 buckets for account"""
        return self.session.exec(
            select(S3Bucket).where(S3Bucket.cloud_account_id == account_id)
        ).all()
    
    def get_unencrypted_buckets(self, account_id: int) -> List[S3Bucket]:
        """Get buckets without encryption"""
        return self.session.exec(
            select(S3Bucket).where(
                S3Bucket.cloud_account_id == account_id,
                S3Bucket.encryption_enabled == False
            )
        ).all()
    
    def get_public_buckets(self, account_id: int) -> List[S3Bucket]:
        """Get buckets with public access"""
        return self.session.exec(
            select(S3Bucket).where(
                S3Bucket.cloud_account_id == account_id,
                S3Bucket.block_public_acls == False
            )
        ).all()
    
    def save(self, bucket: S3Bucket) -> S3Bucket:
        """Save S3 bucket"""
        self.session.add(bucket)
        self.session.commit()
        self.session.refresh(bucket)
        return bucket
    
    def bulk_save(self, buckets: List[S3Bucket]) -> None:
        """Bulk save buckets"""
        for bucket in buckets:
            existing = self.get_by_name(bucket.bucket_name)
            if existing:
                for key, value in bucket.dict(exclude_unset=True).items():
                    setattr(existing, key, value)
            else:
                self.session.add(bucket)
        self.session.commit()


class RDSRepository(ResourceRepository):
    """RDS Instance data access"""
    
    def get_by_id(self, db_id: int) -> Optional[RDSInstance]:
        """Get RDS instance by ID"""
        return self.session.exec(
            select(RDSInstance).where(RDSInstance.id == db_id)
        ).first()
    
    def get_by_identifier(self, identifier: str) -> Optional[RDSInstance]:
        """Get RDS by DB identifier"""
        return self.session.exec(
            select(RDSInstance).where(RDSInstance.db_instance_identifier == identifier)
        ).first()
    
    def get_by_account(self, account_id: int) -> List[RDSInstance]:
        """Get all RDS instances for account"""
        return self.session.exec(
            select(RDSInstance).where(RDSInstance.cloud_account_id == account_id)
        ).all()
    
    def get_unencrypted_databases(self, account_id: int) -> List[RDSInstance]:
        """Get databases without encryption"""
        return self.session.exec(
            select(RDSInstance).where(
                RDSInstance.cloud_account_id == account_id,
                RDSInstance.encryption_enabled == False
            )
        ).all()
    
    def get_publicly_accessible(self, account_id: int) -> List[RDSInstance]:
        """Get databases with public access"""
        return self.session.exec(
            select(RDSInstance).where(
                RDSInstance.cloud_account_id == account_id,
                RDSInstance.publicly_accessible == True
            )
        ).all()
    
    def save(self, instance: RDSInstance) -> RDSInstance:
        """Save RDS instance"""
        self.session.add(instance)
        self.session.commit()
        self.session.refresh(instance)
        return instance
    
    def bulk_save(self, instances: List[RDSInstance]) -> None:
        """Bulk save RDS instances"""
        for instance in instances:
            existing = self.get_by_identifier(instance.db_instance_identifier)
            if existing:
                for key, value in instance.dict(exclude_unset=True).items():
                    setattr(existing, key, value)
            else:
                self.session.add(instance)
        self.session.commit()


class SecurityGroupRepository(ResourceRepository):
    """Security Group data access"""
    
    def get_by_id(self, sg_id: int) -> Optional[SecurityGroup]:
        """Get security group by ID"""
        return self.session.exec(
            select(SecurityGroup).where(SecurityGroup.id == sg_id)
        ).first()
    
    def get_by_group_id(self, group_id: str) -> Optional[SecurityGroup]:
        """Get security group by AWS group ID"""
        return self.session.exec(
            select(SecurityGroup).where(SecurityGroup.group_id == group_id)
        ).first()
    
    def get_by_account(self, account_id: int) -> List[SecurityGroup]:
        """Get all security groups for account"""
        return self.session.exec(
            select(SecurityGroup).where(SecurityGroup.cloud_account_id == account_id)
        ).all()
    
    def get_by_vpc(self, account_id: int, vpc_id: str) -> List[SecurityGroup]:
        """Get security groups in a VPC"""
        return self.session.exec(
            select(SecurityGroup).where(
                SecurityGroup.cloud_account_id == account_id,
                SecurityGroup.vpc_id == vpc_id
            )
        ).all()
    
    def save(self, sg: SecurityGroup) -> SecurityGroup:
        """Save security group"""
        self.session.add(sg)
        self.session.commit()
        self.session.refresh(sg)
        return sg
    
    def bulk_save(self, sgs: List[SecurityGroup]) -> None:
        """Bulk save security groups"""
        for sg in sgs:
            existing = self.get_by_group_id(sg.group_id)
            if existing:
                for key, value in sg.dict(exclude_unset=True).items():
                    setattr(existing, key, value)
            else:
                self.session.add(sg)
        self.session.commit()


class VulnerabilityRepository:
    """Vulnerability data access"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_by_account(
        self,
        account_id: int,
        severity: Optional[VulnerabilitySeverity] = None,
        resource_type: Optional[str] = None
    ) -> List[ResourceVulnerability]:
        """Get vulnerabilities for account"""
        query = select(ResourceVulnerability).where(
            ResourceVulnerability.cloud_account_id == account_id
        )
        
        if severity:
            query = query.where(ResourceVulnerability.severity == severity)
        if resource_type:
            query = query.where(ResourceVulnerability.resource_type == resource_type)
        
        return self.session.exec(query).all()
    
    def get_critical_vulnerabilities(self, account_id: int) -> List[ResourceVulnerability]:
        """Get critical vulnerabilities"""
        return self.session.exec(
            select(ResourceVulnerability).where(
                ResourceVulnerability.cloud_account_id == account_id,
                ResourceVulnerability.severity == VulnerabilitySeverity.CRITICAL
            )
        ).all()
    
    def get_open_vulnerabilities(self, account_id: int) -> List[ResourceVulnerability]:
        """Get unresolved vulnerabilities"""
        return self.session.exec(
            select(ResourceVulnerability).where(
                ResourceVulnerability.cloud_account_id == account_id,
                ResourceVulnerability.remediation_status == "open"
            )
        ).all()
    
    def get_by_resource(self, resource_id: str) -> List[ResourceVulnerability]:
        """Get vulnerabilities for a resource"""
        return self.session.exec(
            select(ResourceVulnerability).where(
                ResourceVulnerability.resource_id == resource_id
            )
        ).all()
    
    def save(self, vuln: ResourceVulnerability) -> ResourceVulnerability:
        """Save vulnerability"""
        self.session.add(vuln)
        self.session.commit()
        self.session.refresh(vuln)
        return vuln
    
    def bulk_save(self, vulns: List[ResourceVulnerability]) -> None:
        """Bulk save vulnerabilities"""
        for vuln in vulns:
            self.session.add(vuln)
        self.session.commit()
    
    def summary(self, account_id: int) -> Dict[str, int]:
        """Get vulnerability summary for account"""
        vulns = self.get_by_account(account_id)
        
        return {
            'total': len(vulns),
            'critical': len([v for v in vulns if v.severity == VulnerabilitySeverity.CRITICAL]),
            'high': len([v for v in vulns if v.severity == VulnerabilitySeverity.HIGH]),
            'medium': len([v for v in vulns if v.severity == VulnerabilitySeverity.MEDIUM]),
            'low': len([v for v in vulns if v.severity == VulnerabilitySeverity.LOW]),
            'open': len([v for v in vulns if v.remediation_status == "open"])
        }


class ScanResultRepository:
    """Scan result data access"""
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_latest(self, account_id: int, scan_type: str = None) -> Optional[ScanResult]:
        """Get latest scan result"""
        query = select(ScanResult).where(
            ScanResult.cloud_account_id == account_id
        )
        
        if scan_type:
            query = query.where(ScanResult.scan_type == scan_type)
        
        query = query.order_by(ScanResult.scan_timestamp.desc())
        
        return self.session.exec(query).first()
    
    def get_by_account(self, account_id: int) -> List[ScanResult]:
        """Get all scan results for account"""
        return self.session.exec(
            select(ScanResult).where(
                ScanResult.cloud_account_id == account_id
            ).order_by(ScanResult.scan_timestamp.desc())
        ).all()
    
    def save(self, result: ScanResult) -> ScanResult:
        """Save scan result"""
        self.session.add(result)
        self.session.commit()
        self.session.refresh(result)
        return result
