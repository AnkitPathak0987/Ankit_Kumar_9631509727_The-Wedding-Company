"""Collection manager for dynamic MongoDB collection operations.

This module provides utilities for creating, managing, and migrating
organization-specific MongoDB collections.
"""

from motor.motor_asyncio import AsyncIOMotorDatabase
import logging

from app.services.exceptions import DatabaseError

logger = logging.getLogger(__name__)


class CollectionManager:
    """Manager for dynamic MongoDB collection operations."""
    
    def __init__(self, db: AsyncIOMotorDatabase):
        """
        Initialize the CollectionManager.
        
        Args:
            db: The MongoDB database instance.
        """
        self.db = db
    
    async def create_collection(self, collection_name: str) -> bool:
        """
        Create a new MongoDB collection.
        
        Args:
            collection_name: The name of the collection to create.
            
        Returns:
            True if collection was created successfully.
            
        Raises:
            DatabaseError: If the collection creation fails.
        """
        try:
            # Check if collection already exists
            if await self.collection_exists(collection_name):
                logger.info(f"Collection {collection_name} already exists")
                return True
            
            # Create the collection
            await self.db.create_collection(collection_name)
            logger.info(f"Created collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to create collection {collection_name}: {str(e)}")
            raise DatabaseError(f"Failed to create collection: {str(e)}")
    
    async def collection_exists(self, collection_name: str) -> bool:
        """
        Check if a collection exists in the database.
        
        Args:
            collection_name: The name of the collection to check.
            
        Returns:
            True if collection exists, False otherwise.
            
        Raises:
            DatabaseError: If the check operation fails.
        """
        try:
            collection_names = await self.db.list_collection_names()
            return collection_name in collection_names
        except Exception as e:
            logger.error(f"Failed to check collection existence: {str(e)}")
            raise DatabaseError(f"Failed to check collection existence: {str(e)}")
    
    async def migrate_data(self, source: str, target: str) -> bool:
        """
        Migrate all data from source collection to target collection.
        
        This method copies all documents from the source collection to the
        target collection. It's used during organization updates when the
        organization name changes.
        
        Args:
            source: The source collection name.
            target: The target collection name.
            
        Returns:
            True if migration was successful.
            
        Raises:
            DatabaseError: If the migration fails.
        """
        try:
            # Check if source collection exists
            if not await self.collection_exists(source):
                logger.warning(f"Source collection {source} does not exist")
                return True  # Nothing to migrate
            
            # Create target collection if it doesn't exist
            if not await self.collection_exists(target):
                await self.create_collection(target)
            
            # Get all documents from source collection
            source_collection = self.db[source]
            target_collection = self.db[target]
            
            # Count documents in source
            source_count = await source_collection.count_documents({})
            
            if source_count == 0:
                logger.info(f"No documents to migrate from {source}")
                return True
            
            # Copy all documents
            cursor = source_collection.find({})
            documents = await cursor.to_list(length=None)
            
            if documents:
                # Remove _id to let MongoDB generate new ones
                for doc in documents:
                    if '_id' in doc:
                        del doc['_id']
                
                await target_collection.insert_many(documents)
                logger.info(f"Migrated {len(documents)} documents from {source} to {target}")
            
            # Verify migration
            target_count = await target_collection.count_documents({})
            if target_count != source_count:
                raise DatabaseError(
                    f"Migration verification failed: source had {source_count} documents, "
                    f"target has {target_count} documents"
                )
            
            return True
        except DatabaseError:
            raise
        except Exception as e:
            logger.error(f"Failed to migrate data from {source} to {target}: {str(e)}")
            raise DatabaseError(f"Failed to migrate data: {str(e)}")
    
    async def delete_collection(self, collection_name: str) -> bool:
        """
        Delete a MongoDB collection.
        
        Args:
            collection_name: The name of the collection to delete.
            
        Returns:
            True if collection was deleted successfully.
            
        Raises:
            DatabaseError: If the deletion fails.
        """
        try:
            # Check if collection exists
            if not await self.collection_exists(collection_name):
                logger.info(f"Collection {collection_name} does not exist")
                return True
            
            # Drop the collection
            await self.db.drop_collection(collection_name)
            logger.info(f"Deleted collection: {collection_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to delete collection {collection_name}: {str(e)}")
            raise DatabaseError(f"Failed to delete collection: {str(e)}")
