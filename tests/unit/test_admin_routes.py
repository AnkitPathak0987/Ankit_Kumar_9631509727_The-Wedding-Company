"""Unit tests for admin API routes."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from fastapi import HTTPException, status
from datetime import datetime

from app.api.routes.admin import login, get_auth_service
from app.models.schemas import LoginRequest, LoginResponse
from app.models.admin import Admin
from app.services.exceptions import AuthenticationError, DatabaseError


@pytest.mark.asyncio
async def test_login_success():
    """Test successful admin login returns JWT token."""
    # Arrange
    request = LoginRequest(email="admin@test.com", password="password123")
    
    mock_admin = Admin(
        id="admin123",
        email="admin@test.com",
        password_hash="$2b$12$hashedpassword",
        organization_id="org123",
        created_at=datetime.utcnow()
    )
    
    mock_service = MagicMock()
    mock_service.authenticate_admin = AsyncMock(return_value=mock_admin)
    mock_service.create_access_token = MagicMock(return_value="mock_jwt_token")
    
    # Act
    response = await login(request, mock_service)
    
    # Assert
    assert isinstance(response, LoginResponse)
    assert response.access_token == "mock_jwt_token"
    assert response.token_type == "bearer"
    mock_service.authenticate_admin.assert_called_once_with("admin@test.com", "password123")
    mock_service.create_access_token.assert_called_once()
    
    # Verify token data contains admin_id and organization_id
    token_data = mock_service.create_access_token.call_args[0][0]
    assert token_data["admin_id"] == "admin123"
    assert token_data["organization_id"] == "org123"


@pytest.mark.asyncio
async def test_login_invalid_credentials():
    """Test login with invalid credentials returns 401."""
    # Arrange
    request = LoginRequest(email="admin@test.com", password="wrongpassword")
    
    mock_service = MagicMock()
    mock_service.authenticate_admin = AsyncMock(
        side_effect=AuthenticationError("Invalid email or password")
    )
    
    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        await login(request, mock_service)
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert "Invalid email or password" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_login_database_error():
    """Test login with database error returns 500."""
    # Arrange
    request = LoginRequest(email="admin@test.com", password="password123")
    
    mock_service = MagicMock()
    mock_service.authenticate_admin = AsyncMock(
        side_effect=DatabaseError("Database connection failed")
    )
    
    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        await login(request, mock_service)
    
    assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert "Database error occurred during login" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_login_unexpected_error():
    """Test login with unexpected error returns 500."""
    # Arrange
    request = LoginRequest(email="admin@test.com", password="password123")
    
    mock_service = MagicMock()
    mock_service.authenticate_admin = AsyncMock(
        side_effect=Exception("Unexpected error")
    )
    
    # Act & Assert
    with pytest.raises(HTTPException) as exc_info:
        await login(request, mock_service)
    
    assert exc_info.value.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert "An unexpected error occurred" in str(exc_info.value.detail)
