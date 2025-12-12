"""Database connection utilities for MongoDB.

This module provides database connection management using Motor (async MongoDB driver)
and FastAPI dependency injection.
"""

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional
import logging

from app.config import get_settings
from app.services.exceptions import DatabaseError

logger = logging.getLogger(__name__)

# Global database client
_client: Optional[AsyncIOMotorClient] = None
_database: Optional[AsyncIOMotorDatabase] = None


async def connect_to_database() -> None:
    """
    Establish connection to MongoDB.
    
    This function should be called during application startup.
    
    Raises:
        DatabaseError: If connection to MongoDB fails.
    """
    global _client, _database
    
    try:
        settings = get_settings()
        logger.info(f"Connecting to MongoDB at {settings.mongodb_url}")
        
        _client = AsyncIOMotorClient(
            settings.mongodb_url,
            serverSelectionTimeoutMS=5000
        )
        
        # Verify connection by pinging the server
        await _client.admin.command('ping')
        
        _database = _client[settings.database_name]
        logger.info(f"Successfully connected to database: {settings.database_name}")
        
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {str(e)}")
        raise DatabaseError(f"Database connection failed: {str(e)}")


async def close_database_connection() -> None:
    """
    Close the MongoDB connection.
    
    This function should be called during application shutdown.
    """
    global _client, _database
    
    if _client:
        logger.info("Closing MongoDB connection")
        _client.close()
        _client = None
        _database = None


def get_database() -> AsyncIOMotorDatabase:
    """
    Get the database instance for dependency injection.
    
    This function is used as a FastAPI dependency to provide
    database access to route handlers and services.
    
    Returns:
        AsyncIOMotorDatabase: The MongoDB database instance.
        
    Raises:
        DatabaseError: If database connection is not established.
    """
    if _database is None:
        raise DatabaseError("Database connection not established. Call connect_to_database() first.")
    return _database


async def get_db() -> AsyncIOMotorDatabase:
    """
    FastAPI dependency for database access.
    
    Usage:
        @app.get("/endpoint")
        async def endpoint(db: AsyncIOMotorDatabase = Depends(get_db)):
            # Use db here
            pass
    
    Returns:
        AsyncIOMotorDatabase: The MongoDB database instance.
    """
    return get_database()


async def create_indexes() -> None:
    """
    Create database indexes for optimal query performance.
    
    This function creates the following indexes:
    - organizations.organization_name (unique) - for fast lookups and uniqueness constraint
    - organizations.admin_id - for admin-to-org queries
    - admins.email (unique) - for authentication lookups
    - admins.organization_id - for org-to-admin queries
    
    This function should be called during application startup after database connection.
    
    Raises:
        DatabaseError: If index creation fails.
    """
    try:
        db = get_database()
        
        # Create indexes for organizations collection
        organizations_collection = db["organizations"]
        
        # Unique index on organization_name for fast lookups and uniqueness constraint
        await organizations_collection.create_index(
            "organization_name",
            unique=True,
            name="idx_organization_name_unique"
        )
        logger.info("Created unique index on organizations.organization_name")
        
        # Index on admin_id for admin-to-org queries
        await organizations_collection.create_index(
            "admin_id",
            name="idx_admin_id"
        )
        logger.info("Created index on organizations.admin_id")
        
        # Create indexes for admins collection
        admins_collection = db["admins"]
        
        # Unique index on email for authentication lookups
        await admins_collection.create_index(
            "email",
            unique=True,
            name="idx_email_unique"
        )
        logger.info("Created unique index on admins.email")
        
        # Index on organization_id for org-to-admin queries
        await admins_collection.create_index(
            "organization_id",
            name="idx_organization_id"
        )
        logger.info("Created index on admins.organization_id")
        
        logger.info("All database indexes created successfully")
        
    except Exception as e:
        logger.error(f"Failed to create database indexes: {str(e)}")
        raise DatabaseError(f"Index creation failed: {str(e)}")
