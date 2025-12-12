"""Admin API routes.

This module provides REST API endpoints for admin authentication including login.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from app.database import get_db
from app.models.schemas import LoginRequest, LoginResponse
from app.services.auth_service import AuthService
from app.repositories.admin_repository import AdminRepository
from app.services.exceptions import AuthenticationError, DatabaseError

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


def get_auth_service(db: AsyncIOMotorDatabase = Depends(get_db)) -> AuthService:
    """
    Dependency to create AuthService with required dependencies.
    
    Args:
        db: The database instance.
        
    Returns:
        AuthService: Configured authentication service instance.
    """
    admin_repo = AdminRepository(db)
    return AuthService(admin_repo)


@router.post("/login", response_model=LoginResponse, status_code=status.HTTP_200_OK)
async def login(
    request: LoginRequest,
    service: AuthService = Depends(get_auth_service)
) -> LoginResponse:
    """
    Admin login endpoint.
    
    This endpoint:
    - Validates admin credentials (email and password)
    - Authenticates the admin against stored bcrypt hash
    - Generates a JWT token containing admin_id and organization_id
    - Returns the JWT token for use in protected endpoints
    
    Args:
        request: Login request containing email and password.
        service: The authentication service (injected dependency).
        
    Returns:
        LoginResponse: JWT access token and token type with 200 status.
        
    Raises:
        HTTPException 400: If input validation fails.
        HTTPException 401: If email doesn't exist or password is incorrect.
        HTTPException 500: If database operations fail.
        
    Requirements: 5.1, 5.2, 5.3, 5.4, 5.5, 5.6
    """
    try:
        logger.info(f"POST /admin/login - Login attempt for email: {request.email}")
        
        # Authenticate admin
        admin = await service.authenticate_admin(request.email, request.password)
        
        # Create JWT token with admin_id and organization_id
        token_data = {
            "admin_id": str(admin.id),
            "organization_id": str(admin.organization_id)
        }
        access_token = service.create_access_token(token_data)
        
        logger.info(f"Successfully authenticated admin: {request.email}")
        
        return LoginResponse(
            access_token=access_token,
            token_type="bearer"
        )
        
    except AuthenticationError as e:
        logger.warning(f"Authentication failed for {request.email}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )
    except DatabaseError as e:
        logger.error(f"Database error during login: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error occurred during login"
        )
    except Exception as e:
        logger.error(f"Unexpected error during login: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred"
        )