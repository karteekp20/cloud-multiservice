"""Inventory API Routes

REST endpoints for inventory discovery, status, and vulnerability management.
"""

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlmodel import Session

from app.core.database import get_session
from app.models import CloudAccount
from app.repositories.accounts import AccountRepository
from app.inventory.service import InventoryService
from app.inventory.vulnerability.scanner import VulnerabilityScanner
from app.core.logging import get_logger


logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/inventory", tags=["inventory"])


@router.post("/accounts/{account_id}/discover")
async def trigger_discovery(
    account_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    """
    Trigger resource discovery for a verified account.
    
    Runs discovery in background and returns immediately.
    """
    
    repo = AccountRepository(session)
    account = repo.get_by_id(account_id)
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    if account.onboarding_status.value != 'verified':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Account status is {account.onboarding_status.value}, must be verified"
        )
    
    # Run discovery in background
    inventory_service = InventoryService(session)
    background_tasks.add_task(
        inventory_service.discover_all_resources,
        account=account
    )
    
    return {
        "status": "discovery_started",
        "account_id": account_id,
        "message": "Resource discovery initiated, will run in background"
    }


@router.post("/accounts/{account_id}/scan-vulnerabilities")
async def scan_vulnerabilities(
    account_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    """
    Trigger vulnerability scan for resources.
    
    Runs scan in background and returns immediately.
    """
    
    repo = AccountRepository(session)
    account = repo.get_by_id(account_id)
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    # Run scan in background
    scanner = VulnerabilityScanner(session)
    background_tasks.add_task(
        scanner.scan_account,
        account=account
    )
    
    return {
        "status": "scan_started",
        "account_id": account_id,
        "message": "Vulnerability scan initiated, will run in background"
    }


@router.get("/accounts/{account_id}")
async def get_inventory(
    account_id: int,
    session: Session = Depends(get_session)
):
    """Get current inventory for account"""
    
    repo = AccountRepository(session)
    account = repo.get_by_id(account_id)
    
    if not account:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    inventory_service = InventoryService(session)
    inventory = inventory_service.get_account_inventory(account_id)
    
    return inventory


@router.get("/accounts/{account_id}/resources/ec2")
async def list_ec2_instances(
    account_id: int,
    session: Session = Depends(get_session)
):
    """List EC2 instances for account"""
    
    from app.inventory.repositories import EC2Repository
    
    repo = AccountRepository(session)
    if not repo.get_by_id(account_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    ec2_repo = EC2Repository(session)
    instances = ec2_repo.get_by_account(account_id)
    
    return {
        "count": len(instances),
        "instances": [i.dict() for i in instances]
    }


@router.get("/accounts/{account_id}/resources/s3")
async def list_s3_buckets(
    account_id: int,
    session: Session = Depends(get_session)
):
    """List S3 buckets for account"""
    
    from app.inventory.repositories import S3Repository
    
    repo = AccountRepository(session)
    if not repo.get_by_id(account_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    s3_repo = S3Repository(session)
    buckets = s3_repo.get_by_account(account_id)
    
    return {
        "count": len(buckets),
        "buckets": [b.dict() for b in buckets]
    }


@router.get("/accounts/{account_id}/resources/rds")
async def list_rds_instances(
    account_id: int,
    session: Session = Depends(get_session)
):
    """List RDS instances for account"""
    
    from app.inventory.repositories import RDSRepository
    
    repo = AccountRepository(session)
    if not repo.get_by_id(account_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    rds_repo = RDSRepository(session)
    instances = rds_repo.get_by_account(account_id)
    
    return {
        "count": len(instances),
        "databases": [i.dict() for i in instances]
    }


@router.get("/accounts/{account_id}/vulnerabilities")
async def get_vulnerabilities(
    account_id: int,
    severity: str = None,
    status_filter: str = None,
    session: Session = Depends(get_session)
):
    """Get vulnerabilities for account"""
    
    from app.inventory.repositories import VulnerabilityRepository
    
    repo = AccountRepository(session)
    if not repo.get_by_id(account_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    vuln_repo = VulnerabilityRepository(session)
    
    if severity and severity == 'critical':
        vulnerabilities = vuln_repo.get_critical_vulnerabilities(account_id)
    else:
        vulnerabilities = vuln_repo.get_by_account(account_id)
    
    # Filter by remediation status if provided
    if status_filter:
        vulnerabilities = [v for v in vulnerabilities if v.remediation_status == status_filter]
    
    summary = vuln_repo.summary(account_id)
    
    return {
        "account_id": account_id,
        "summary": summary,
        "vulnerabilities": [v.dict() for v in vulnerabilities]
    }


@router.get("/accounts/{account_id}/vulnerabilities/{resource_id}")
async def get_resource_vulnerabilities(
    account_id: int,
    resource_id: str,
    session: Session = Depends(get_session)
):
    """Get vulnerabilities for a specific resource"""
    
    from app.inventory.repositories import VulnerabilityRepository
    
    repo = AccountRepository(session)
    if not repo.get_by_id(account_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    vuln_repo = VulnerabilityRepository(session)
    vulnerabilities = vuln_repo.get_by_resource(resource_id)
    
    return {
        "resource_id": resource_id,
        "vulnerabilities": [v.dict() for v in vulnerabilities]
    }


@router.patch("/accounts/{account_id}/vulnerabilities/{vuln_id}/remediate")
async def mark_vulnerability_remediated(
    account_id: int,
    vuln_id: int,
    session: Session = Depends(get_session)
):
    """Mark vulnerability as remediated"""
    
    from app.inventory.repositories import VulnerabilityRepository
    
    repo = AccountRepository(session)
    if not repo.get_by_id(account_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found"
        )
    
    vuln_repo = VulnerabilityRepository(session)
    
    # Get and update vulnerability
    query = session.query(ResourceVulnerability).filter(
        ResourceVulnerability.id == vuln_id,
        ResourceVulnerability.cloud_account_id == account_id
    )
    vuln = query.first()
    
    if not vuln:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vulnerability not found"
        )
    
    vuln.remediation_status = "resolved"
    vuln.remediated_at = datetime.utcnow()
    session.add(vuln)
    session.commit()
    
    return {
        "status": "success",
        "vulnerability_id": vuln_id,
        "remediation_status": "resolved"
    }
