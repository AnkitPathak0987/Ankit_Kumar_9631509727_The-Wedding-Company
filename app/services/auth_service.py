"""Authentication service for password hashing and JWT token management.

This module provides authentication-related functionality including password
hashing with bcrypt, JWT token creation and validation, and admin authentication.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging
import hashlib

import bcrypt
from jose import JWTError, jwt

from app.config import get_settings
from app.models.admin import Admin
from app.repositories.admin_repository import AdminRepository
from app.services.exceptions import AuthenticationError

logger = logging.getLogger(__name__)


class AuthService:
    """Service for authentication operations including password hashing and JWT management."""
    
    def __init__(self, admin_repo: AdminRepository):
        """
        Initialize the AuthService.
        
        Args:
            admin_repo: Repository for admin data access.
        """
        self.admin_repo = admin_repo
        self.settings = get_settings()
    
    def _prepare_password(self, password: str) -> bytes:
        """
        Prepare password for bcrypt hashing.
        
        Bcrypt has a 72-byte limit. For passwords longer than 72 bytes,
        we use SHA256 to hash them first, ensuring consistent behavior.
        
        Args:
            password: The plaintext password.
            
        Returns:
            bytes: Password bytes ready for bcrypt (max 72 bytes).
        """
        password_bytes = password.encode('utf-8')
        
        # If password is longer than 72 bytes, hash it with SHA256 first
        if len(password_bytes) > 72:
            # Use SHA256 to reduce long passwords to a fixed size
            password_hash = hashlib.sha256(password_bytes).hexdigest()
            password_bytes = password_hash.encode('utf-8')
        
        return password_bytes
    
    def hash_password(self, password: str) -> str:
        """
        Hash a password using bcrypt.
        
        Bcrypt has a 72-byte limit. Passwords longer than 72 bytes are
        first hashed with SHA256 to ensure they fit within the limit.
        
        Args:
            password: The plaintext password to hash.
            
        Returns:
            str: The bcrypt hashed password.
        """
        # Prepare password (handle >72 byte passwords)
        password_bytes = self._prepare_password(password)
        
        # Generate salt and hash with bcrypt
        salt = bcrypt.gensalt(rounds=self.settings.bcrypt_rounds)
        hashed = bcrypt.hashpw(password_bytes, salt)
        
        logger.debug("Password hashed successfully")
        return hashed.decode('utf-8')
    
    def verify_password(self, plain: str, hashed: str) -> bool:
        """
        Verify a plaintext password against a bcrypt hash.
        
        Bcrypt has a 72-byte limit. Passwords longer than 72 bytes are
        first hashed with SHA256 to ensure they fit within the limit.
        
        Args:
            plain: The plaintext password to verify.
            hashed: The bcrypt hash to verify against.
            
        Returns:
            bool: True if the password matches the hash, False otherwise.
        """
        try:
            # Prepare password (handle >72 byte passwords)
            password_bytes = self._prepare_password(plain)
            hashed_bytes = hashed.encode('utf-8')
            
            # Verify with bcrypt
            is_valid = bcrypt.checkpw(password_bytes, hashed_bytes)
            logger.debug(f"Password verification result: {is_valid}")
            return is_valid
        except Exception as e:
            logger.warning(f"Password verification failed: {str(e)}")
            return False
    
    def create_access_token(self, data: dict) -> str:
        """
        Create a JWT access token.
        
        Args:
            data: Dictionary containing claims to encode in the token.
                  Should include admin_id and organization_id.
            
        Returns:
            str: The encoded JWT token.
        """
        to_encode = data.copy()
        
        # Add expiration time
        expire = datetime.utcnow() + timedelta(hours=self.settings.jwt_expiration_hours)
        to_encode.update({
            "exp": expire,
            "iat": datetime.utcnow()
        })
        
        # Encode the JWT token
        encoded_jwt = jwt.encode(
            to_encode,
            self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm
        )
        
        logger.info(f"Created access token for admin_id: {data.get('admin_id')}")
        return encoded_jwt
    
    def decode_token(self, token: str) -> Dict[str, Any]:
        """
        Decode and validate a JWT token.
        
        Args:
            token: The JWT token to decode.
            
        Returns:
            dict: The decoded token payload containing claims.
            
        Raises:
            AuthenticationError: If the token is invalid or expired.
        """
        try:
            payload = jwt.decode(
                token,
                self.settings.jwt_secret_key,
                algorithms=[self.settings.jwt_algorithm]
            )
            
            # Verify expiration is present
            if "exp" not in payload:
                raise AuthenticationError("Token missing expiration claim")
            
            logger.debug("Token decoded successfully")
            return payload
            
        except JWTError as e:
            logger.warning(f"Token decode failed: {str(e)}")
            raise AuthenticationError(f"Invalid or expired token: {str(e)}")
    
    async def authenticate_admin(self, email: str, password: str) -> Optional[Admin]:
        """
        Authenticate an admin user with email and password.
        
        Args:
            email: The admin's email address.
            password: The admin's plaintext password.
            
        Returns:
            Admin: The authenticated admin object if credentials are valid.
            None: If authentication fails.
            
        Raises:
            AuthenticationError: If authentication fails due to invalid credentials.
        """
        # Find admin by email
        admin = await self.admin_repo.find_by_email(email)
        
        if not admin:
            logger.warning(f"Authentication failed: Admin not found for email {email}")
            raise AuthenticationError("Invalid email or password")
        
        # Verify password
        if not self.verify_password(password, admin.password_hash):
            logger.warning(f"Authentication failed: Invalid password for email {email}")
            raise AuthenticationError("Invalid email or password")
        
        logger.info(f"Admin authenticated successfully: {email}")
        return admin
