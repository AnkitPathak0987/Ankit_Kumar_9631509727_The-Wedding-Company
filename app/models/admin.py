"""Admin model"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, EmailStr


class Admin(BaseModel):
    """Admin user model representing organization administrators"""
    id: Optional[str] = Field(default=None, alias="_id")
    email: EmailStr = Field(...)
    password_hash: str = Field(..., min_length=1)
    organization_id: str = Field(..., min_length=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        populate_by_name = True
        json_schema_extra = {
            "example": {
                "email": "admin@acme.com",
                "password_hash": "$2b$12$...",
                "organization_id": "507f1f77bcf86cd799439011",
                "created_at": "2024-01-01T00:00:00Z"
            }
        }
