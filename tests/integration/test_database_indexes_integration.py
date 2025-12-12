"""Integration tests for database index creation.

This test verifies that indexes are created correctly when the application starts.
Note: This requires a running MongoDB instance.
"""
import pytest
from motor.motor_asyncio import AsyncIOMotorClient
from app.config import get_settings
from app.database import connect_to_database, create_indexes, close_database_connection


@pytest.mark.asyncio
@pytest.mark.integration
async def test_indexes_created_on_startup():
    """
    Integration test to verify that all required indexes are created.
    
    This test:
    1. Connects to the test database
    2. Creates indexes
    3. Verifies that all indexes exist with correct properties
    4. Cleans up the connection
    """
    try:
        # Connect to database
        await connect_to_database()
        
        # Create indexes
        await create_indexes()
        
        # Get database connection to verify indexes
        settings = get_settings()
        client = AsyncIOMotorClient(settings.mongodb_url)
        db = client[settings.database_name]
        
        # Verify organizations collection indexes
        org_indexes = await db["organizations"].index_information()
        
        # Check for organization_name unique index
        assert "idx_organization_name_unique" in org_indexes
        assert org_indexes["idx_organization_name_unique"]["unique"] is True
        assert org_indexes["idx_organization_name_unique"]["key"] == [("organization_name", 1)]
        
        # Check for admin_id index
        assert "idx_admin_id" in org_indexes
        assert org_indexes["idx_admin_id"]["key"] == [("admin_id", 1)]
        
        # Verify admins collection indexes
        admin_indexes = await db["admins"].index_information()
        
        # Check for email unique index
        assert "idx_email_unique" in admin_indexes
        assert admin_indexes["idx_email_unique"]["unique"] is True
        assert admin_indexes["idx_email_unique"]["key"] == [("email", 1)]
        
        # Check for organization_id index
        assert "idx_organization_id" in admin_indexes
        assert admin_indexes["idx_organization_id"]["key"] == [("organization_id", 1)]
        
        # Close client
        client.close()
        
    finally:
        # Clean up
        await close_database_connection()


@pytest.mark.asyncio
@pytest.mark.integration
async def test_duplicate_organization_name_prevented_by_index():
    """
    Integration test to verify that the unique index on organization_name
    prevents duplicate organization names.
    
    Note: This test requires a running MongoDB instance.
    """
    try:
        # Connect to database
        await connect_to_database()
        await create_indexes()
        
        settings = get_settings()
        client = AsyncIOMotorClient(settings.mongodb_url)
        db = client[settings.database_name]
        
        # Clean up any existing test data
        await db["organizations"].delete_many({"organization_name": "test_org_unique"})
        
        # Insert first organization
        await db["organizations"].insert_one({
            "organization_name": "test_org_unique",
            "collection_name": "org_test_org_unique",
            "admin_id": "test_admin_id"
        })
        
        # Try to insert duplicate - should fail due to unique index
        with pytest.raises(Exception) as exc_info:
            await db["organizations"].insert_one({
                "organization_name": "test_org_unique",
                "collection_name": "org_test_org_unique_2",
                "admin_id": "test_admin_id_2"
            })
        
        # Verify it's a duplicate key error
        assert "duplicate key error" in str(exc_info.value).lower() or "E11000" in str(exc_info.value)
        
        # Clean up
        await db["organizations"].delete_many({"organization_name": "test_org_unique"})
        client.close()
        
    finally:
        await close_database_connection()
