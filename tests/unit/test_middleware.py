"""Unit tests for API middleware"""
import pytest
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from unittest.mock import MagicMock
from pydantic import ValidationError as PydanticValidationError

from app.api.middleware import (
    org_service_exception_handler,
    validation_exception_handler,
    generic_exception_handler
)
from app.services.exceptions import (
    ValidationError,
    DuplicateOrganizationError,
    OrganizationNotFoundError,
    AuthenticationError,
    AuthorizationError,
    DatabaseError
)


@pytest.fixture
def mock_request():
    """Create a mock FastAPI request"""
    request = MagicMock(spec=Request)
    request.url = "http://test.com/api/test"
    return request


class TestOrgServiceExceptionHandler:
    """Tests for custom exception handler"""
    
    @pytest.mark.asyncio
    async def test_validation_error_returns_400(self, mock_request):
        """Test that ValidationError returns 400 status code"""
        exc = ValidationError("Invalid input data")
        
        response = await org_service_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "ValidationError" in response.body.decode()
        assert "Invalid input data" in response.body.decode()
    
    @pytest.mark.asyncio
    async def test_duplicate_organization_error_returns_409(self, mock_request):
        """Test that DuplicateOrganizationError returns 409 status code"""
        exc = DuplicateOrganizationError("Organization already exists")
        
        response = await org_service_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_409_CONFLICT
        assert "DuplicateOrganizationError" in response.body.decode()
        assert "Organization already exists" in response.body.decode()
    
    @pytest.mark.asyncio
    async def test_organization_not_found_error_returns_404(self, mock_request):
        """Test that OrganizationNotFoundError returns 404 status code"""
        exc = OrganizationNotFoundError("Organization not found")
        
        response = await org_service_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "OrganizationNotFoundError" in response.body.decode()
        assert "Organization not found" in response.body.decode()
    
    @pytest.mark.asyncio
    async def test_authentication_error_returns_401(self, mock_request):
        """Test that AuthenticationError returns 401 status code"""
        exc = AuthenticationError("Invalid credentials")
        
        response = await org_service_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        assert "AuthenticationError" in response.body.decode()
        assert "Invalid credentials" in response.body.decode()
        # Check for WWW-Authenticate header
        assert "WWW-Authenticate" in response.headers
        assert response.headers["WWW-Authenticate"] == "Bearer"
    
    @pytest.mark.asyncio
    async def test_authorization_error_returns_403(self, mock_request):
        """Test that AuthorizationError returns 403 status code"""
        exc = AuthorizationError("Access denied")
        
        response = await org_service_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "AuthorizationError" in response.body.decode()
        assert "Access denied" in response.body.decode()
    
    @pytest.mark.asyncio
    async def test_database_error_returns_500(self, mock_request):
        """Test that DatabaseError returns 500 status code"""
        exc = DatabaseError("Database connection failed")
        
        response = await org_service_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "DatabaseError" in response.body.decode()
        assert "Database connection failed" in response.body.decode()
    
    @pytest.mark.asyncio
    async def test_error_response_format(self, mock_request):
        """Test that error response has correct JSON format"""
        exc = ValidationError("Test error message")
        
        response = await org_service_exception_handler(mock_request, exc)
        
        body = response.body.decode()
        assert '"error"' in body
        assert '"type"' in body
        assert '"message"' in body


class TestValidationExceptionHandler:
    """Tests for Pydantic validation exception handler"""
    
    @pytest.mark.asyncio
    async def test_validation_exception_returns_400(self, mock_request):
        """Test that validation errors return 400 status code"""
        # Create a mock validation error
        errors = [
            {
                "loc": ("body", "email"),
                "msg": "field required",
                "type": "value_error.missing"
            }
        ]
        exc = RequestValidationError(errors)
        
        response = await validation_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "ValidationError" in response.body.decode()
        assert "Request validation failed" in response.body.decode()
    
    @pytest.mark.asyncio
    async def test_validation_exception_includes_field_details(self, mock_request):
        """Test that validation errors include field details"""
        errors = [
            {
                "loc": ("body", "organization_name"),
                "msg": "field required",
                "type": "value_error.missing"
            }
        ]
        exc = RequestValidationError(errors)
        
        response = await validation_exception_handler(mock_request, exc)
        
        body = response.body.decode()
        assert "organization_name" in body
        assert "field required" in body
        assert "details" in body


class TestGenericExceptionHandler:
    """Tests for generic exception handler"""
    
    @pytest.mark.asyncio
    async def test_generic_exception_returns_500(self, mock_request):
        """Test that unexpected exceptions return 500 status code"""
        exc = Exception("Unexpected error")
        
        response = await generic_exception_handler(mock_request, exc)
        
        assert response.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
        assert "InternalServerError" in response.body.decode()
        assert "An unexpected error occurred" in response.body.decode()
    
    @pytest.mark.asyncio
    async def test_generic_exception_hides_details(self, mock_request):
        """Test that generic handler doesn't expose internal error details"""
        exc = Exception("Internal database connection string: mongodb://secret")
        
        response = await generic_exception_handler(mock_request, exc)
        
        body = response.body.decode()
        # Should not expose the actual error message
        assert "secret" not in body
        assert "An unexpected error occurred" in body
