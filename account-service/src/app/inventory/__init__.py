"""Inventory Module

Manages cloud resource discovery, tracking, and vulnerability assessment.
Provides a pluggable architecture for different resource types and scanning strategies.
"""

from app.inventory.service import InventoryService
from app.inventory.resource_registry import ResourceRegistry
from app.inventory.vulnerability.scanner import VulnerabilityScanner

__all__ = [
    'InventoryService',
    'ResourceRegistry',
    'VulnerabilityScanner'
]
