"""FastAPI dependencies for authentication and database access.

This module provides dependency injection functions for FastAPI routes,
including database access and JWT authentication.
"""

from typing import Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from app.database import get_db
from app.services.auth_service import AuthService
from app.repositories.admin_repository import AdminRepository
from app.services.exceptions import AuthenticationError, DatabaseError

logger = logging.getLogger(__name__)

# OAuth2 password bearer scheme for JWT token authentication
# The tokenUrl should point to the login endpoint
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/admin/login")


async def get_current_admin(
    token: str = Depends(oauth2_scheme),
    db: AsyncIOMotorDatabase = Depends(get_db)
) -> Dict[str, Any]:
    """
    FastAPI dependency for JWT authentication.
    
    This dependency validates the JWT token from the Authorization header
    and returns the decoded token payload containing admin_id and organization_id.
    
    Args:
        token: The JWT token from the Authorization header (extracted by oauth2_scheme).
        db: The database instance for admin repository access.
        
    Returns:
        dict: The decoded token payload containing:
            - admin_id: The authenticated admin's ID
            - organization_id: The admin's organization ID
            - exp: Token expiration timestamp
            - iat: Token issued-at timestamp
            
    Raises:
        HTTPException: 401 Unauthorized if token is invalid or expired.
        
    Usage:
        @app.get("/protected")
        async def protected_route(current_admin: dict = Depends(get_current_admin)):
            admin_id = current_admin["admin_id"]
            # Use admin_id for authorization checks
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        # Create auth service to decode token
        admin_repo = AdminRepository(db)
        auth_service = AuthService(admin_repo)
        
        # Decode and validate the token
        payload = auth_service.decode_token(token)
        
        # Verify required claims are present
        admin_id: str = payload.get("admin_id")
        organization_id: str = payload.get("organization_id")
        
        if admin_id is None or organization_id is None:
            logger.warning("Token missing required claims")
            raise credentials_exception
        
        logger.debug(f"Authenticated admin_id: {admin_id}")
        return payload
        
    except AuthenticationError as e:
        logger.warning(f"Authentication failed: {str(e)}")
        raise credentials_exception
    except DatabaseError as e:
        logger.error(f"Database error during authentication: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service temporarily unavailable"
        )
    except Exception as e:
        logger.error(f"Unexpected error during authentication: {str(e)}")
        raise credentials_exception


# Re-export get_db for convenience
__all__ = ["get_db", "get_current_admin", "oauth2_scheme"]
