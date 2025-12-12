"""FastAPI application entry point for Organization Management Service.

This module initializes the FastAPI application, registers routers,
configures middleware, and sets up global exception handlers.
"""

import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError

from app.config import get_settings
from app.database import connect_to_database, close_database_connection, create_indexes
from app.api.routes import organization, admin
from app.services.exceptions import (
    OrgServiceException,
    ValidationError,
    DuplicateOrganizationError,
    OrganizationNotFoundError,
    AuthenticationError,
    AuthorizationError,
    DatabaseError
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load settings
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager for startup and shutdown events.
    
    Handles database connection on startup and cleanup on shutdown.
    
    Args:
        app: The FastAPI application instance.
        
    Yields:
        None: Control to the application during its lifetime.
    """
    # Startup
    logger.info("Starting Organization Management Service...")
    await connect_to_database()
    logger.info("Database connection established")
    await create_indexes()
    logger.info("Database indexes created")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Organization Management Service...")
    await close_database_connection()
    logger.info("Database connection closed")


# Create FastAPI application
app = FastAPI(
    title="Organization Management Service",
    description="Multi-tenant backend system for managing organizations with dynamic collection creation",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json"
)


# Configure CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Register routers
app.include_router(organization.router)
app.include_router(admin.router)


# Global exception handlers

@app.exception_handler(ValidationError)
async def validation_error_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """
    Handle ValidationError exceptions.
    
    Args:
        request: The incoming request.
        exc: The validation error exception.
        
    Returns:
        JSONResponse: Error response with 400 status.
    """
    logger.warning(f"Validation error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "type": "ValidationError",
                "message": str(exc)
            }
        }
    )


@app.exception_handler(DuplicateOrganizationError)
async def duplicate_organization_error_handler(
    request: Request, 
    exc: DuplicateOrganizationError
) -> JSONResponse:
    """
    Handle DuplicateOrganizationError exceptions.
    
    Args:
        request: The incoming request.
        exc: The duplicate organization error exception.
        
    Returns:
        JSONResponse: Error response with 409 status.
    """
    logger.warning(f"Duplicate organization error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "error": {
                "type": "DuplicateOrganizationError",
                "message": str(exc)
            }
        }
    )


@app.exception_handler(OrganizationNotFoundError)
async def organization_not_found_error_handler(
    request: Request, 
    exc: OrganizationNotFoundError
) -> JSONResponse:
    """
    Handle OrganizationNotFoundError exceptions.
    
    Args:
        request: The incoming request.
        exc: The organization not found error exception.
        
    Returns:
        JSONResponse: Error response with 404 status.
    """
    logger.warning(f"Organization not found: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": {
                "type": "OrganizationNotFoundError",
                "message": str(exc)
            }
        }
    )


@app.exception_handler(AuthenticationError)
async def authentication_error_handler(
    request: Request, 
    exc: AuthenticationError
) -> JSONResponse:
    """
    Handle AuthenticationError exceptions.
    
    Args:
        request: The incoming request.
        exc: The authentication error exception.
        
    Returns:
        JSONResponse: Error response with 401 status.
    """
    logger.warning(f"Authentication error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={
            "error": {
                "type": "AuthenticationError",
                "message": str(exc)
            }
        }
    )


@app.exception_handler(AuthorizationError)
async def authorization_error_handler(
    request: Request, 
    exc: AuthorizationError
) -> JSONResponse:
    """
    Handle AuthorizationError exceptions.
    
    Args:
        request: The incoming request.
        exc: The authorization error exception.
        
    Returns:
        JSONResponse: Error response with 403 status.
    """
    logger.warning(f"Authorization error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content={
            "error": {
                "type": "AuthorizationError",
                "message": str(exc)
            }
        }
    )


@app.exception_handler(DatabaseError)
async def database_error_handler(request: Request, exc: DatabaseError) -> JSONResponse:
    """
    Handle DatabaseError exceptions.
    
    Args:
        request: The incoming request.
        exc: The database error exception.
        
    Returns:
        JSONResponse: Error response with 500 status.
    """
    logger.error(f"Database error: {str(exc)}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "type": "DatabaseError",
                "message": "A database error occurred"
            }
        }
    )


@app.exception_handler(RequestValidationError)
async def request_validation_error_handler(
    request: Request, 
    exc: RequestValidationError
) -> JSONResponse:
    """
    Handle Pydantic RequestValidationError exceptions.
    
    Args:
        request: The incoming request.
        exc: The request validation error exception.
        
    Returns:
        JSONResponse: Error response with 400 status.
    """
    logger.warning(f"Request validation error: {exc.errors()}")
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "type": "RequestValidationError",
                "message": "Invalid request data",
                "details": exc.errors()
            }
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """
    Handle all other unhandled exceptions.
    
    Args:
        request: The incoming request.
        exc: The unhandled exception.
        
    Returns:
        JSONResponse: Error response with 500 status.
    """
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": {
                "type": "InternalServerError",
                "message": "An unexpected error occurred"
            }
        }
    )


@app.get("/", tags=["health"])
async def root() -> dict:
    """
    Root endpoint for health check.
    
    Returns:
        dict: Service status information.
    """
    return {
        "service": "Organization Management Service",
        "status": "running",
        "version": "1.0.0"
    }


@app.get("/health", tags=["health"])
async def health_check() -> dict:
    """
    Health check endpoint.
    
    Returns:
        dict: Health status information.
    """
    return {
        "status": "healthy",
        "service": "Organization Management Service"
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level="info"
    )
