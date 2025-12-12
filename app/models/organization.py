"""Organization model"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class Organization(BaseModel):
    """Organization model representing tenant metadata in Master Database"""
    id: Optional[str] = Field(default=None, alias="_id")
    organization_name: str = Field(..., min_length=1, max_length=100)
    collection_name: str = Field(..., min_length=1)
    admin_id: Optional[str] = Field(default=None, min_length=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "organization_name": "acme_corp",
                "collection_name": "org_acme_corp",
                "admin_id": "507f1f77bcf86cd799439011",
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z"
            }
        }
