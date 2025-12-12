"""Organization service for business logic operations.

This module provides business logic for organization management including
creation, retrieval, updates, and deletion with proper validation and
authorization.
"""

from datetime import datetime
from typing import Optional
import logging

from app.models.organization import Organization
from app.models.admin import Admin
from app.models.schemas import CreateOrgRequest, OrgResponse
from app.repositories.organization_repository import OrganizationRepository
from app.repositories.admin_repository import AdminRepository
from app.repositories.collection_manager import CollectionManager
from app.services.auth_service import AuthService
from app.services.exceptions import (
    DuplicateOrganizationError,
    OrganizationNotFoundError,
    AuthorizationError,
    ValidationError
)

logger = logging.getLogger(__name__)


class OrganizationService:
    """Service for organization management operations."""
    
    def __init__(
        self,
        org_repo: OrganizationRepository,
        admin_repo: AdminRepository,
        collection_mgr: CollectionManager,
        auth_service: AuthService
    ):
        """
        Initialize the OrganizationService.
        
        Args:
            org_repo: Repository for organization data access.
            admin_repo: Repository for admin data access.
            collection_mgr: Manager for collection operations.
            auth_service: Service for authentication operations.
        """
        self.org_repo = org_repo
        self.admin_repo = admin_repo
        self.collection_mgr = collection_mgr
        self.auth_service = auth_service
    
    def _generate_collection_name(self, org_name: str) -> str:
        """
        Generate collection name following the pattern org_<organization_name>.
        
        Args:
            org_name: The organization name.
            
        Returns:
            str: The generated collection name.
        """
        return f"org_{org_name}"
    
    async def create_organization(self, request: CreateOrgRequest) -> OrgResponse:
        """
        Create a new organization with admin account.
        
        This method:
        1. Validates that the organization name doesn't already exist
        2. Generates a unique collection name
        3. Creates a MongoDB collection for the organization
        4. Creates an admin user with hashed password
        5. Stores organization metadata in the Master Database
        
        Args:
            request: The organization creation request containing organization_name,
                    email, and password.
        
        Returns:
            OrgResponse: The created organization details.
        
        Raises:
            DuplicateOrganizationError: If organization name already exists.
            ValidationError: If input validation fails.
            DatabaseError: If database operations fail.
        """
        logger.info(f"Creating organization: {request.organization_name}")
        
        # Validate that organization name doesn't already exist (Requirement 1.1)
        existing_org = await self.org_repo.find_by_name(request.organization_name)
        if existing_org:
            logger.warning(f"Organization name already exists: {request.organization_name}")
            raise DuplicateOrganizationError(
                f"Organization '{request.organization_name}' already exists"
            )
        
        # Generate collection name following pattern org_<organization_name> (Requirement 1.2)
        collection_name = self._generate_collection_name(request.organization_name)
        logger.debug(f"Generated collection name: {collection_name}")
        
        # Create MongoDB collection (Requirement 1.3)
        await self.collection_mgr.create_collection(collection_name)
        logger.info(f"Created collection: {collection_name}")
        
        # Hash password using bcrypt (Requirement 1.4)
        password_hash = self.auth_service.hash_password(request.password)
        
        # Create organization metadata first (to get org_id for admin)
        now = datetime.utcnow()
        org = Organization(
            organization_name=request.organization_name,
            collection_name=collection_name,
            admin_id=None,  # Temporary, will be updated after admin creation
            created_at=now,
            updated_at=now
        )
        
        # Create organization in database
        created_org = await self.org_repo.create(org)
        
        # Create admin user (Requirement 1.4)
        admin = Admin(
            email=request.email,
            password_hash=password_hash,
            organization_id=created_org.id,
            created_at=now
        )
        
        created_admin = await self.admin_repo.create(admin)
        
        # Update organization with admin_id (Requirement 1.5)
        await self.org_repo.update(
            created_org.id,
            {"admin_id": created_admin.id, "updated_at": datetime.utcnow()}
        )
        created_org.admin_id = created_admin.id
        
        logger.info(
            f"Successfully created organization: {request.organization_name} "
            f"with admin: {request.email}"
        )
        
        # Return success response (Requirement 1.6)
        return OrgResponse(
            organization_name=created_org.organization_name,
            collection_name=created_org.collection_name,
            admin_email=created_admin.email,
            created_at=created_org.created_at
        )
    
    async def get_organization(self, org_name: str) -> OrgResponse:
        """
        Retrieve organization details by name.
        
        Args:
            org_name: The organization name to retrieve.
        
        Returns:
            OrgResponse: The organization details.
        
        Raises:
            OrganizationNotFoundError: If organization doesn't exist.
            DatabaseError: If database operations fail.
        """
        logger.info(f"Retrieving organization: {org_name}")
        
        # Query Master Database for organization (Requirement 2.1)
        org = await self.org_repo.find_by_name(org_name)
        
        # Return error if not found (Requirement 2.3)
        if not org:
            logger.warning(f"Organization not found: {org_name}")
            raise OrganizationNotFoundError(f"Organization '{org_name}' not found")
        
        # Get admin details
        admin = await self.admin_repo.find_by_id(org.admin_id)
        if not admin:
            logger.error(f"Admin not found for organization: {org_name}")
            raise OrganizationNotFoundError(
                f"Admin not found for organization '{org_name}'"
            )
        
        logger.info(f"Successfully retrieved organization: {org_name}")
        
        # Return complete organization details (Requirement 2.2)
        return OrgResponse(
            organization_name=org.organization_name,
            collection_name=org.collection_name,
            admin_email=admin.email,
            created_at=org.created_at
        )
    
    async def update_organization(
        self,
        org_name: str,
        request: CreateOrgRequest,
        current_admin_id: str
    ) -> OrgResponse:
        """
        Update organization details with authorization check.
        
        This method:
        1. Validates the new organization name doesn't conflict
        2. Creates a new collection if name changed
        3. Migrates data from old to new collection
        4. Updates admin credentials if provided
        5. Updates organization metadata
        
        Args:
            org_name: The current organization name.
            request: The update request with new organization details.
            current_admin_id: The ID of the authenticated admin making the request.
        
        Returns:
            OrgResponse: The updated organization details.
        
        Raises:
            OrganizationNotFoundError: If organization doesn't exist.
            AuthorizationError: If user is not authorized to update.
            DuplicateOrganizationError: If new name conflicts with existing org.
            DatabaseError: If database operations fail.
        """
        logger.info(f"Updating organization: {org_name}")
        
        # Find existing organization
        org = await self.org_repo.find_by_name(org_name)
        if not org:
            logger.warning(f"Organization not found for update: {org_name}")
            raise OrganizationNotFoundError(f"Organization '{org_name}' not found")
        
        # Verify authorization - only the org's admin can update
        if org.admin_id != current_admin_id:
            logger.warning(
                f"Unauthorized update attempt on {org_name} by admin {current_admin_id}"
            )
            raise AuthorizationError(
                "You are not authorized to update this organization"
            )
        
        # Get current admin
        admin = await self.admin_repo.find_by_id(org.admin_id)
        if not admin:
            raise OrganizationNotFoundError(
                f"Admin not found for organization '{org_name}'"
            )
        
        old_collection_name = org.collection_name
        new_collection_name = old_collection_name
        
        # Check if organization name is changing
        if request.organization_name != org.organization_name:
            # Validate new name doesn't conflict (Requirement 3.1)
            existing_org = await self.org_repo.find_by_name(request.organization_name)
            if existing_org and existing_org.id != org.id:
                logger.warning(
                    f"Cannot update to existing organization name: {request.organization_name}"
                )
                raise DuplicateOrganizationError(
                    f"Organization '{request.organization_name}' already exists"
                )
            
            # Generate new collection name (Requirement 3.2)
            new_collection_name = self._generate_collection_name(request.organization_name)
            logger.debug(f"New collection name: {new_collection_name}")
            
            # Create new collection
            await self.collection_mgr.create_collection(new_collection_name)
            
            # Migrate data from old to new collection (Requirement 3.3, 3.6)
            await self.collection_mgr.migrate_data(old_collection_name, new_collection_name)
            logger.info(f"Migrated data from {old_collection_name} to {new_collection_name}")
        
        # Update admin credentials if password changed (Requirement 3.4)
        admin_updates = {}
        if request.email != admin.email:
            admin_updates["email"] = request.email
        
        # Hash new password (Requirement 3.4)
        new_password_hash = self.auth_service.hash_password(request.password)
        if new_password_hash != admin.password_hash:
            admin_updates["password_hash"] = new_password_hash
        
        if admin_updates:
            await self.admin_repo.update(admin.id, admin_updates)
            logger.info(f"Updated admin credentials for {org_name}")
        
        # Update organization metadata (Requirement 3.5)
        org_updates = {
            "organization_name": request.organization_name,
            "collection_name": new_collection_name,
            "updated_at": datetime.utcnow()
        }
        
        await self.org_repo.update(org.id, org_updates)
        logger.info(f"Updated organization metadata for {org_name}")
        
        # Delete old collection if name changed
        if old_collection_name != new_collection_name:
            await self.collection_mgr.delete_collection(old_collection_name)
            logger.info(f"Deleted old collection: {old_collection_name}")
        
        logger.info(f"Successfully updated organization: {org_name}")
        
        return OrgResponse(
            organization_name=request.organization_name,
            collection_name=new_collection_name,
            admin_email=request.email,
            created_at=org.created_at
        )
    
    async def delete_organization(
        self,
        org_name: str,
        current_admin_id: str
    ) -> bool:
        """
        Delete an organization with authorization check.
        
        This method:
        1. Authenticates the requesting user
        2. Removes the organization's collection
        3. Removes organization metadata from Master Database
        
        Args:
            org_name: The organization name to delete.
            current_admin_id: The ID of the authenticated admin making the request.
        
        Returns:
            bool: True if deletion was successful.
        
        Raises:
            OrganizationNotFoundError: If organization doesn't exist.
            AuthorizationError: If user is not authorized to delete.
            DatabaseError: If database operations fail.
        """
        logger.info(f"Deleting organization: {org_name}")
        
        # Find organization
        org = await self.org_repo.find_by_name(org_name)
        if not org:
            logger.warning(f"Organization not found for deletion: {org_name}")
            raise OrganizationNotFoundError(f"Organization '{org_name}' not found")
        
        # Verify authorization - only the org's admin can delete (Requirement 4.1, 4.4)
        if org.admin_id != current_admin_id:
            logger.warning(
                f"Unauthorized delete attempt on {org_name} by admin {current_admin_id}"
            )
            raise AuthorizationError(
                "You are not authorized to delete this organization"
            )
        
        # Delete organization's collection (Requirement 4.2)
        await self.collection_mgr.delete_collection(org.collection_name)
        logger.info(f"Deleted collection: {org.collection_name}")
        
        # Delete admin user
        await self.admin_repo.delete(org.admin_id)
        logger.info(f"Deleted admin for organization: {org_name}")
        
        # Delete organization metadata from Master Database (Requirement 4.3)
        await self.org_repo.delete(org.id)
        logger.info(f"Deleted organization metadata: {org_name}")
        
        logger.info(f"Successfully deleted organization: {org_name}")
        
        # Return success response (Requirement 4.5)
        return True
