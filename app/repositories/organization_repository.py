"""Organization repository for database operations.

This module provides data access methods for Organization entities
in the Master Database.
"""

from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import logging

from app.models.organization import Organization
from app.services.exceptions import DatabaseError

logger = logging.getLogger(__name__)


class OrganizationRepository:
    """Repository for Organization data access operations."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        """
        Initialize the OrganizationRepository.
        
        Args:
            db: The MongoDB database instance.
        """
        self.collection = db["organizations"]
    
    async def create(self, org: Organization) -> Organization:
        """
        Create a new organization in the database.
        
        Args:
            org: The Organization object to create.
            
        Returns:
            Organization: The created organization with assigned ID.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            org_dict = org.model_dump(by_alias=True, exclude={"id"})
            result = await self.collection.insert_one(org_dict)
            org.id = str(result.inserted_id)
            logger.info(f"Created organization: {org.organization_name} with ID: {org.id}")
            return org
        except Exception as e:
            logger.error(f"Failed to create organization: {str(e)}")
            raise DatabaseError(f"Failed to create organization: {str(e)}")
    
    async def find_by_name(self, name: str) -> Optional[Organization]:
        """
        Find an organization by its name.
        
        Args:
            name: The organization name to search for.
            
        Returns:
            Organization if found, None otherwise.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            doc = await self.collection.find_one({"organization_name": name})
            if doc:
                doc["_id"] = str(doc["_id"])
                return Organization(**doc)
            return None
        except Exception as e:
            logger.error(f"Failed to find organization by name: {str(e)}")
            raise DatabaseError(f"Failed to find organization: {str(e)}")
    
    async def find_by_id(self, org_id: str) -> Optional[Organization]:
        """
        Find an organization by its ID.
        
        Args:
            org_id: The organization ID to search for.
            
        Returns:
            Organization if found, None otherwise.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            if not ObjectId.is_valid(org_id):
                return None
            
            doc = await self.collection.find_one({"_id": ObjectId(org_id)})
            if doc:
                doc["_id"] = str(doc["_id"])
                return Organization(**doc)
            return None
        except Exception as e:
            logger.error(f"Failed to find organization by ID: {str(e)}")
            raise DatabaseError(f"Failed to find organization: {str(e)}")
    
    async def update(self, org_id: str, updates: dict) -> bool:
        """
        Update an organization's fields.
        
        Args:
            org_id: The organization ID to update.
            updates: Dictionary of fields to update.
            
        Returns:
            True if update was successful, False if organization not found.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            if not ObjectId.is_valid(org_id):
                return False
            
            result = await self.collection.update_one(
                {"_id": ObjectId(org_id)},
                {"$set": updates}
            )
            
            if result.matched_count > 0:
                logger.info(f"Updated organization ID: {org_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to update organization: {str(e)}")
            raise DatabaseError(f"Failed to update organization: {str(e)}")
    
    async def delete(self, org_id: str) -> bool:
        """
        Delete an organization from the database.
        
        Args:
            org_id: The organization ID to delete.
            
        Returns:
            True if deletion was successful, False if organization not found.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            if not ObjectId.is_valid(org_id):
                return False
            
            result = await self.collection.delete_one({"_id": ObjectId(org_id)})
            
            if result.deleted_count > 0:
                logger.info(f"Deleted organization ID: {org_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete organization: {str(e)}")
            raise DatabaseError(f"Failed to delete organization: {str(e)}")
