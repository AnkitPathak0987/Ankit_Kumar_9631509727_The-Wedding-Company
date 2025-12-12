"""Unit tests for AuthService"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock

from app.services.auth_service import AuthService
from app.models.admin import Admin
from app.services.exceptions import AuthenticationError


@pytest.fixture
def mock_admin_repo():
    """Create a mock AdminRepository"""
    return MagicMock()


@pytest.fixture
def auth_service(mock_admin_repo):
    """Create an AuthService instance with mocked dependencies"""
    return AuthService(admin_repo=mock_admin_repo)


class TestPasswordHashing:
    """Tests for password hashing functionality"""
    
    def test_hash_password_returns_bcrypt_hash(self, auth_service):
        """Test that hash_password returns a valid bcrypt hash"""
        password = "test_password_123"
        hashed = auth_service.hash_password(password)
        
        # Bcrypt hashes start with $2b$ and are 60 characters long
        assert hashed.startswith("$2b$")
        assert len(hashed) == 60
    
    def test_hash_password_different_for_same_input(self, auth_service):
        """Test that hashing the same password twice produces different hashes (due to salt)"""
        password = "test_password_123"
        hash1 = auth_service.hash_password(password)
        hash2 = auth_service.hash_password(password)
        
        # Hashes should be different due to random salt
        assert hash1 != hash2
    
    def test_verify_password_correct_password(self, auth_service):
        """Test that verify_password returns True for correct password"""
        password = "test_password_123"
        hashed = auth_service.hash_password(password)
        
        assert auth_service.verify_password(password, hashed) is True
    
    def test_verify_password_incorrect_password(self, auth_service):
        """Test that verify_password returns False for incorrect password"""
        password = "test_password_123"
        wrong_password = "wrong_password"
        hashed = auth_service.hash_password(password)
        
        assert auth_service.verify_password(wrong_password, hashed) is False
    
    def test_verify_password_invalid_hash(self, auth_service):
        """Test that verify_password returns False for invalid hash"""
        password = "test_password_123"
        invalid_hash = "not_a_valid_hash"
        
        assert auth_service.verify_password(password, invalid_hash) is False


class TestJWTTokens:
    """Tests for JWT token creation and validation"""
    
    def test_create_access_token_returns_string(self, auth_service):
        """Test that create_access_token returns a JWT string"""
        data = {"admin_id": "123", "organization_id": "456"}
        token = auth_service.create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 0
        # JWT tokens have 3 parts separated by dots
        assert token.count(".") == 2
    
    def test_create_access_token_includes_claims(self, auth_service):
        """Test that created token includes the provided claims"""
        data = {"admin_id": "123", "organization_id": "456"}
        token = auth_service.create_access_token(data)
        
        decoded = auth_service.decode_token(token)
        
        assert decoded["admin_id"] == "123"
        assert decoded["organization_id"] == "456"
    
    def test_create_access_token_includes_expiration(self, auth_service):
        """Test that created token includes expiration claim"""
        data = {"admin_id": "123", "organization_id": "456"}
        token = auth_service.create_access_token(data)
        
        decoded = auth_service.decode_token(token)
        
        assert "exp" in decoded
        assert "iat" in decoded
    
    def test_decode_token_valid_token(self, auth_service):
        """Test that decode_token successfully decodes a valid token"""
        data = {"admin_id": "123", "organization_id": "456"}
        token = auth_service.create_access_token(data)
        
        decoded = auth_service.decode_token(token)
        
        assert decoded["admin_id"] == "123"
        assert decoded["organization_id"] == "456"
    
    def test_decode_token_invalid_token(self, auth_service):
        """Test that decode_token raises AuthenticationError for invalid token"""
        invalid_token = "invalid.token.here"
        
        with pytest.raises(AuthenticationError):
            auth_service.decode_token(invalid_token)
    
    def test_decode_token_tampered_token(self, auth_service):
        """Test that decode_token raises AuthenticationError for tampered token"""
        data = {"admin_id": "123", "organization_id": "456"}
        token = auth_service.create_access_token(data)
        
        # Tamper with the token
        tampered_token = token[:-5] + "xxxxx"
        
        with pytest.raises(AuthenticationError):
            auth_service.decode_token(tampered_token)


class TestAuthenticateAdmin:
    """Tests for admin authentication"""
    
    @pytest.mark.asyncio
    async def test_authenticate_admin_valid_credentials(self, auth_service, mock_admin_repo):
        """Test successful authentication with valid credentials"""
        password = "test_password_123"
        hashed = auth_service.hash_password(password)
        
        admin = Admin(
            id="123",
            email="admin@test.com",
            password_hash=hashed,
            organization_id="456",
            created_at=datetime.utcnow()
        )
        
        mock_admin_repo.find_by_email = AsyncMock(return_value=admin)
        
        result = await auth_service.authenticate_admin("admin@test.com", password)
        
        assert result is not None
        assert result.email == "admin@test.com"
        assert result.id == "123"
    
    @pytest.mark.asyncio
    async def test_authenticate_admin_invalid_email(self, auth_service, mock_admin_repo):
        """Test authentication fails with non-existent email"""
        mock_admin_repo.find_by_email = AsyncMock(return_value=None)
        
        with pytest.raises(AuthenticationError, match="Invalid email or password"):
            await auth_service.authenticate_admin("nonexistent@test.com", "password")
    
    @pytest.mark.asyncio
    async def test_authenticate_admin_invalid_password(self, auth_service, mock_admin_repo):
        """Test authentication fails with incorrect password"""
        password = "correct_password"
        wrong_password = "wrong_password"
        hashed = auth_service.hash_password(password)
        
        admin = Admin(
            id="123",
            email="admin@test.com",
            password_hash=hashed,
            organization_id="456",
            created_at=datetime.utcnow()
        )
        
        mock_admin_repo.find_by_email = AsyncMock(return_value=admin)
        
        with pytest.raises(AuthenticationError, match="Invalid email or password"):
            await auth_service.authenticate_admin("admin@test.com", wrong_password)
