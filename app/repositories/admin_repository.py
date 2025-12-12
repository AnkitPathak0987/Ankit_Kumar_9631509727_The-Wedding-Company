"""Admin repository for database operations.

This module provides data access methods for Admin entities
in the Master Database.
"""

from typing import Optional
from motor.motor_asyncio import AsyncIOMotorDatabase
from bson import ObjectId
import logging

from app.models.admin import Admin
from app.services.exceptions import DatabaseError

logger = logging.getLogger(__name__)


class AdminRepository:
    """Repository for Admin data access operations."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        """
        Initialize the AdminRepository.
        
        Args:
            db: The MongoDB database instance.
        """
        self.collection = db["admins"]
    
    async def create(self, admin: Admin) -> Admin:
        """
        Create a new admin user in the database.
        
        Args:
            admin: The Admin object to create.
            
        Returns:
            Admin: The created admin with assigned ID.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            admin_dict = admin.model_dump(by_alias=True, exclude={"id"})
            result = await self.collection.insert_one(admin_dict)
            admin.id = str(result.inserted_id)
            logger.info(f"Created admin: {admin.email} with ID: {admin.id}")
            return admin
        except Exception as e:
            logger.error(f"Failed to create admin: {str(e)}")
            raise DatabaseError(f"Failed to create admin: {str(e)}")
    
    async def find_by_email(self, email: str) -> Optional[Admin]:
        """
        Find an admin by their email address.
        
        Args:
            email: The email address to search for.
            
        Returns:
            Admin if found, None otherwise.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            doc = await self.collection.find_one({"email": email})
            if doc:
                doc["_id"] = str(doc["_id"])
                return Admin(**doc)
            return None
        except Exception as e:
            logger.error(f"Failed to find admin by email: {str(e)}")
            raise DatabaseError(f"Failed to find admin: {str(e)}")
    
    async def find_by_id(self, admin_id: str) -> Optional[Admin]:
        """
        Find an admin by their ID.
        
        Args:
            admin_id: The admin ID to search for.
            
        Returns:
            Admin if found, None otherwise.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            if not ObjectId.is_valid(admin_id):
                return None
            
            doc = await self.collection.find_one({"_id": ObjectId(admin_id)})
            if doc:
                doc["_id"] = str(doc["_id"])
                return Admin(**doc)
            return None
        except Exception as e:
            logger.error(f"Failed to find admin by ID: {str(e)}")
            raise DatabaseError(f"Failed to find admin: {str(e)}")
    
    async def update(self, admin_id: str, updates: dict) -> bool:
        """
        Update an admin's fields.
        
        Args:
            admin_id: The admin ID to update.
            updates: Dictionary of fields to update.
            
        Returns:
            True if update was successful, False if admin not found.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            if not ObjectId.is_valid(admin_id):
                return False
            
            result = await self.collection.update_one(
                {"_id": ObjectId(admin_id)},
                {"$set": updates}
            )
            
            if result.matched_count > 0:
                logger.info(f"Updated admin ID: {admin_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to update admin: {str(e)}")
            raise DatabaseError(f"Failed to update admin: {str(e)}")
    
    async def delete(self, admin_id: str) -> bool:
        """
        Delete an admin from the database.
        
        Args:
            admin_id: The admin ID to delete.
            
        Returns:
            True if deletion was successful, False if admin not found.
            
        Raises:
            DatabaseError: If the database operation fails.
        """
        try:
            if not ObjectId.is_valid(admin_id):
                return False
            
            result = await self.collection.delete_one({"_id": ObjectId(admin_id)})
            
            if result.deleted_count > 0:
                logger.info(f"Deleted admin ID: {admin_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete admin: {str(e)}")
            raise DatabaseError(f"Failed to delete admin: {str(e)}")
