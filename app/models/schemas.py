"""Request and Response DTOs (Data Transfer Objects)"""
from datetime import datetime
from pydantic import BaseModel, Field, EmailStr, field_validator
import re


class CreateOrgRequest(BaseModel):
    """Request schema for creating a new organization"""
    organization_name: str = Field(..., min_length=1, max_length=100)
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=8)

    @field_validator('organization_name')
    @classmethod
    def validate_organization_name(cls, v: str) -> str:
        """Validate organization name contains only allowed characters for collection naming"""
        if not re.match(r'^[a-zA-Z0-9_]+$', v):
            raise ValueError('Organization name must contain only alphanumeric characters and underscores')
        return v

    class Config:
        json_schema_extra = {
            "example": {
                "organization_name": "acme_corp",
                "email": "admin@acme.com",
                "password": "securepassword123"
            }
        }


class OrgResponse(BaseModel):
    """Response schema for organization data"""
    organization_name: str
    collection_name: str
    admin_email: str
    created_at: datetime

    class Config:
        json_schema_extra = {
            "example": {
                "organization_name": "acme_corp",
                "collection_name": "org_acme_corp",
                "admin_email": "admin@acme.com",
                "created_at": "2024-01-01T00:00:00Z"
            }
        }


class LoginRequest(BaseModel):
    """Request schema for admin login"""
    email: EmailStr = Field(...)
    password: str = Field(..., min_length=1)

    class Config:
        json_schema_extra = {
            "example": {
                "email": "admin@acme.com",
                "password": "securepassword123"
            }
        }


class LoginResponse(BaseModel):
    """Response schema for successful login"""
    access_token: str
    token_type: str = "bearer"

    class Config:
        json_schema_extra = {
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                "token_type": "bearer"
            }
        }
