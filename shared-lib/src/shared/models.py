"""Shared data models"""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class CloudAccountBase(BaseModel):
    """Base model for cloud accounts"""
    name: str
    provider: str
    account_number: str


class CloudAccountCreate(CloudAccountBase):
    """Model for creating cloud accounts"""
    pass


class CloudAccountUpdate(BaseModel):
    """Model for updating cloud accounts"""
    name: Optional[str] = None
    status: Optional[str] = None


class CloudAccountResponse(CloudAccountBase):
    """Model for cloud account responses"""
    id: str
    status: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True
