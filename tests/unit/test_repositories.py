"""Unit tests for repository layer."""

import pytest
from datetime import datetime
from app.models.organization import Organization
from app.models.admin import Admin


def test_organization_model_creation():
    """Test that Organization model can be created with valid data."""
    org = Organization(
        organization_name="test_org",
        collection_name="org_test_org",
        admin_id="507f1f77bcf86cd799439011",
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )
    assert org.organization_name == "test_org"
    assert org.collection_name == "org_test_org"
    assert org.admin_id == "507f1f77bcf86cd799439011"


def test_admin_model_creation():
    """Test that Admin model can be created with valid data."""
    admin = Admin(
        email="admin@test.com",
        password_hash="$2b$12$hashed_password",
        organization_id="507f1f77bcf86cd799439011",
        created_at=datetime.utcnow()
    )
    assert admin.email == "admin@test.com"
    assert admin.password_hash == "$2b$12$hashed_password"
    assert admin.organization_id == "507f1f77bcf86cd799439011"


def test_organization_model_validation():
    """Test that Organization model validates required fields."""
    with pytest.raises(Exception):
        Organization(
            organization_name="",  # Empty name should fail
            collection_name="org_test",
            admin_id="507f1f77bcf86cd799439011"
        )
