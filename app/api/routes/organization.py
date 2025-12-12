"""Organization API routes.

This module provides REST API endpoints for organization management including
creation, retrieval, updates, and deletion.
"""

from typing import Dict, Any
from fastapi import APIRouter, Depends, HTTPException, status, Query
from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from app.database import get_db
from app.api.dependencies import get_current_admin
from app.models.schemas import CreateOrgRequest, OrgResponse
from app.services.organization_service import OrganizationService
from app.services.auth_service import AuthService
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.admin_repository import AdminRepository
from app.repositories.collection_manager import CollectionManager
from app.services.exceptions import (
    DuplicateOrganizationError,
    OrganizationNotFoundError,
    AuthorizationError,
    ValidationError,
    DatabaseError
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/org", tags=["organizations"])


def get_organization_service(db: AsyncIOMotorDatabase = Depends(get_db)) -> OrganizationService:
    """
    Dependency to create OrganizationService with all required dependencies.
    
    Args:
        db: The database instance.
        
    Returns:
        OrganizationService: Configured organization service instance.
    """
    org_repo = OrganizationRepository(db)
    admin_repo = AdminRepository(db)
    collection_mgr = CollectionManager(db)
    auth_service = AuthService(admin_repo)
    
    return OrganizationService(org_repo, admin_repo, collection_mgr, auth_service)


@router.post("/create", response_model=OrgResponse, status_code=status.HTTP_201_CREATED)
async def create_organization(
    request: CreateOrgRequest,
    service: OrganizationService = Depends(get_organization_service)
) -> OrgResponse:
    """
    Create a new organization with admin account.
    
    This endpoint:
    - Validates that the organization name doesn't already exist
    - Creates a dedicated MongoDB collection for the organization
    - Creates an admin user with securely hashed password
    - Stores organization metadata in the Master Database
    
    Args:
        request: Organization creation request containing organization_name, email, and password.
        service: The organization service (injected dependency).
        
    Returns:
        OrgResponse: The created organization details with 201 status.
        
    Raises:
        HTTPException 400: If input validation fails.
        HTTPException 409: If organization name already exists.
        HTTPException 500: If database operations fail.
        
    Requirements: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7
    """
    try:
        logger.info(f"POST /org/create - Creating organization: {request.organization_name}")
        result = await service.create_organization(request)
        logger.info(f"Successfully created organization: {request.organization_name}")
        return result
        
    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except DuplicateOrganizationError as e:
        logger.warning(f"Duplicate organization: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )



@router.get("/get", response_model=OrgResponse, status_code=status.HTTP_200_OK)
async def get_organization(
    organization_name: str = Query(..., description="The organization name to retrieve"),
    service: OrganizationService = Depends(get_organization_service)
) -> OrgResponse:
    """
    Retrieve organization details by name.
    
    This endpoint queries the Master Database for organization metadata
    and returns complete organization details including admin information.
    
    Args:
        organization_name: The organization name to retrieve (query parameter).
        service: The organization service (injected dependency).
        
    Returns:
        OrgResponse: The organization details with 200 status.
        
    Raises:
        HTTPException 400: If organization_name is invalid.
        HTTPException 404: If organization doesn't exist.
        HTTPException 500: If database operations fail.
        
    Requirements: 2.1, 2.2, 2.3
    """
    try:
        logger.info(f"GET /org/get - Retrieving organization: {organization_name}")
        result = await service.get_organization(organization_name)
        logger.info(f"Successfully retrieved organization: {organization_name}")
        return result
        
    except OrganizationNotFoundError as e:
        logger.warning(f"Organization not found: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )



@router.put("/update", response_model=OrgResponse, status_code=status.HTTP_200_OK)
async def update_organization(
    organization_name: str = Query(..., description="The current organization name to update"),
    request: CreateOrgRequest = ...,
    current_admin: Dict[str, Any] = Depends(get_current_admin),
    service: OrganizationService = Depends(get_organization_service)
) -> OrgResponse:
    """
    Update organization details (protected endpoint).
    
    This endpoint requires JWT authentication and allows the organization admin to:
    - Update the organization name (with data migration)
    - Update admin email
    - Update admin password
    
    Only the authenticated admin of the organization can perform updates.
    
    Args:
        organization_name: The current organization name (query parameter).
        request: The update request with new organization details.
        current_admin: The authenticated admin (injected from JWT token).
        service: The organization service (injected dependency).
        
    Returns:
        OrgResponse: The updated organization details with 200 status.
        
    Raises:
        HTTPException 400: If input validation fails.
        HTTPException 401: If JWT token is invalid or expired.
        HTTPException 403: If user is not authorized to update this organization.
        HTTPException 404: If organization doesn't exist.
        HTTPException 409: If new organization name conflicts with existing org.
        HTTPException 500: If database operations fail.
        
    Requirements: 3.1, 3.2, 3.3, 3.4, 3.5, 3.6, 8.1
    """
    try:
        admin_id = current_admin["admin_id"]
        logger.info(
            f"PUT /org/update - Admin {admin_id} updating organization: {organization_name}"
        )
        
        result = await service.update_organization(organization_name, request, admin_id)
        logger.info(f"Successfully updated organization: {organization_name}")
        return result
        
    except OrganizationNotFoundError as e:
        logger.warning(f"Organization not found: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        logger.warning(f"Authorization error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except DuplicateOrganizationError as e:
        logger.warning(f"Duplicate organization: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )



@router.delete("/delete", status_code=status.HTTP_200_OK)
async def delete_organization(
    organization_name: str = Query(..., description="The organization name to delete"),
    current_admin: Dict[str, Any] = Depends(get_current_admin),
    service: OrganizationService = Depends(get_organization_service)
) -> Dict[str, str]:
    """
    Delete an organization (protected endpoint).
    
    This endpoint requires JWT authentication and allows the organization admin to:
    - Delete the organization's dedicated MongoDB collection
    - Remove organization metadata from the Master Database
    - Remove the admin account
    
    Only the authenticated admin of the organization can perform deletion.
    
    Args:
        organization_name: The organization name to delete (query parameter).
        current_admin: The authenticated admin (injected from JWT token).
        service: The organization service (injected dependency).
        
    Returns:
        dict: Success message with 200 status.
        
    Raises:
        HTTPException 401: If JWT token is invalid or expired.
        HTTPException 403: If user is not authorized to delete this organization.
        HTTPException 404: If organization doesn't exist.
        HTTPException 500: If database operations fail.
        
    Requirements: 4.1, 4.2, 4.3, 4.4, 4.5, 8.2
    """
    try:
        admin_id = current_admin["admin_id"]
        logger.info(
            f"DELETE /org/delete - Admin {admin_id} deleting organization: {organization_name}"
        )
        
        await service.delete_organization(organization_name, admin_id)
        logger.info(f"Successfully deleted organization: {organization_name}")
        
        return {
            "message": f"Organization '{organization_name}' successfully deleted"
        }
        
    except OrganizationNotFoundError as e:
        logger.warning(f"Organization not found: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except AuthorizationError as e:
        logger.warning(f"Authorization error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(e)
        )
    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
