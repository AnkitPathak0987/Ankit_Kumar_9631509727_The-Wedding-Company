"""Unit tests for database index creation."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from app.database import create_indexes
from app.services.exceptions import DatabaseError


@pytest.mark.asyncio
async def test_create_indexes_success():
    """Test that all required indexes are created successfully."""
    # Mock database and collections
    mock_db = MagicMock()
    mock_org_collection = MagicMock()
    mock_admin_collection = MagicMock()
    
    # Set up collection mocks
    mock_db.__getitem__ = MagicMock(side_effect=lambda x: {
        "organizations": mock_org_collection,
        "admins": mock_admin_collection
    }[x])
    
    # Mock create_index as async
    mock_org_collection.create_index = AsyncMock()
    mock_admin_collection.create_index = AsyncMock()
    
    # Patch get_database to return our mock
    with patch('app.database.get_database', return_value=mock_db):
        await create_indexes()
    
    # Verify organizations collection indexes
    assert mock_org_collection.create_index.call_count == 2
    
    # Check organization_name unique index
    org_calls = mock_org_collection.create_index.call_args_list
    assert any(
        call[0][0] == "organization_name" and 
        call[1].get("unique") is True and
        call[1].get("name") == "idx_organization_name_unique"
        for call in org_calls
    )
    
    # Check admin_id index
    assert any(
        call[0][0] == "admin_id" and
        call[1].get("name") == "idx_admin_id"
        for call in org_calls
    )
    
    # Verify admins collection indexes
    assert mock_admin_collection.create_index.call_count == 2
    
    # Check email unique index
    admin_calls = mock_admin_collection.create_index.call_args_list
    assert any(
        call[0][0] == "email" and
        call[1].get("unique") is True and
        call[1].get("name") == "idx_email_unique"
        for call in admin_calls
    )
    
    # Check organization_id index
    assert any(
        call[0][0] == "organization_id" and
        call[1].get("name") == "idx_organization_id"
        for call in admin_calls
    )


@pytest.mark.asyncio
async def test_create_indexes_database_error():
    """Test that DatabaseError is raised when index creation fails."""
    mock_db = MagicMock()
    mock_org_collection = MagicMock()
    
    # Set up collection mock to raise exception
    mock_db.__getitem__ = MagicMock(return_value=mock_org_collection)
    mock_org_collection.create_index = AsyncMock(side_effect=Exception("Index creation failed"))
    
    # Patch get_database to return our mock
    with patch('app.database.get_database', return_value=mock_db):
        with pytest.raises(DatabaseError) as exc_info:
            await create_indexes()
        
        assert "Index creation failed" in str(exc_info.value)
