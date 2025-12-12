"""Unit tests for API dependencies"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi import HTTPException

from app.api.dependencies import get_current_admin, oauth2_scheme
from app.services.exceptions import AuthenticationError, DatabaseError
from app.models.admin import Admin
from datetime import datetime


@pytest.fixture
def mock_db():
    """Create a mock database instance"""
    return MagicMock()


@pytest.fixture
def mock_auth_service():
    """Create a mock AuthService"""
    return MagicMock()


class TestGetCurrentAdmin:
    """Tests for get_current_admin dependency"""
    
    @pytest.mark.asyncio
    async def test_get_current_admin_valid_token(self, mock_db):
        """Test that get_current_admin returns payload for valid token"""
        # Create a valid token payload
        token_payload = {
            "admin_id": "123",
            "organization_id": "456",
            "exp": 1234567890,
            "iat": 1234567800
        }
        
        # Mock the AuthService to return the payload
        with patch("app.api.dependencies.AuthService") as MockAuthService:
            mock_auth_instance = MagicMock()
            mock_auth_instance.decode_token.return_value = token_payload
            MockAuthService.return_value = mock_auth_instance
            
            result = await get_current_admin(token="valid_token", db=mock_db)
            
            assert result["admin_id"] == "123"
            assert result["organization_id"] == "456"
            assert "exp" in result
            assert "iat" in result
    
    @pytest.mark.asyncio
    async def test_get_current_admin_invalid_token(self, mock_db):
        """Test that get_current_admin raises HTTPException for invalid token"""
        # Mock the AuthService to raise AuthenticationError
        with patch("app.api.dependencies.AuthService") as MockAuthService:
            mock_auth_instance = MagicMock()
            mock_auth_instance.decode_token.side_effect = AuthenticationError("Invalid token")
            MockAuthService.return_value = mock_auth_instance
            
            with pytest.raises(HTTPException) as exc_info:
                await get_current_admin(token="invalid_token", db=mock_db)
            
            assert exc_info.value.status_code == 401
            assert "Could not validate credentials" in exc_info.value.detail
    
    @pytest.mark.asyncio
    async def test_get_current_admin_missing_admin_id(self, mock_db):
        """Test that get_current_admin raises HTTPException when admin_id is missing"""
        # Token payload missing admin_id
        token_payload = {
            "organization_id": "456",
            "exp": 1234567890,
            "iat": 1234567800
        }
        
        with patch("app.api.dependencies.AuthService") as MockAuthService:
            mock_auth_instance = MagicMock()
            mock_auth_instance.decode_token.return_value = token_payload
            MockAuthService.return_value = mock_auth_instance
            
            with pytest.raises(HTTPException) as exc_info:
                await get_current_admin(token="token_without_admin_id", db=mock_db)
            
            assert exc_info.value.status_code == 401
    
    @pytest.mark.asyncio
    async def test_get_current_admin_missing_organization_id(self, mock_db):
        """Test that get_current_admin raises HTTPException when organization_id is missing"""
        # Token payload missing organization_id
        token_payload = {
            "admin_id": "123",
            "exp": 1234567890,
            "iat": 1234567800
        }
        
        with patch("app.api.dependencies.AuthService") as MockAuthService:
            mock_auth_instance = MagicMock()
            mock_auth_instance.decode_token.return_value = token_payload
            MockAuthService.return_value = mock_auth_instance
            
            with pytest.raises(HTTPException) as exc_info:
                await get_current_admin(token="token_without_org_id", db=mock_db)
            
            assert exc_info.value.status_code == 401
    
    @pytest.mark.asyncio
    async def test_get_current_admin_database_error(self, mock_db):
        """Test that get_current_admin handles database errors appropriately"""
        with patch("app.api.dependencies.AdminRepository") as MockAdminRepo:
            MockAdminRepo.side_effect = DatabaseError("Database connection failed")
            
            with pytest.raises(HTTPException) as exc_info:
                await get_current_admin(token="valid_token", db=mock_db)
            
            assert exc_info.value.status_code == 503
            assert "Service temporarily unavailable" in exc_info.value.detail


class TestOAuth2Scheme:
    """Tests for OAuth2 password bearer scheme"""
    
    def test_oauth2_scheme_exists(self):
        """Test that oauth2_scheme is properly configured"""
        assert oauth2_scheme is not None
        # OAuth2PasswordBearer stores the tokenUrl in the model
        assert oauth2_scheme.model.flows.password.tokenUrl == "/admin/login"
