"""Middleware for error handling and request processing.

This module provides FastAPI middleware for consistent error responses
and exception handling across the application.
"""

from fastapi import Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
import logging
from typing import Union

from app.services.exceptions import (
    OrgServiceException,
    ValidationError,
    DuplicateOrganizationError,
    OrganizationNotFoundError,
    AuthenticationError,
    AuthorizationError,
    DatabaseError
)

logger = logging.getLogger(__name__)


async def org_service_exception_handler(
    request: Request,
    exc: OrgServiceException
) -> JSONResponse:
    """
    Handle custom OrgServiceException errors.
    
    This handler provides consistent error response format for all
    custom exceptions in the application.
    
    Args:
        request: The FastAPI request object.
        exc: The exception that was raised.
        
    Returns:
        JSONResponse: Formatted error response.
    """
    # Map exception types to HTTP status codes
    status_code_map = {
        ValidationError: status.HTTP_400_BAD_REQUEST,
        DuplicateOrganizationError: status.HTTP_409_CONFLICT,
        OrganizationNotFoundError: status.HTTP_404_NOT_FOUND,
        AuthenticationError: status.HTTP_401_UNAUTHORIZED,
        AuthorizationError: status.HTTP_403_FORBIDDEN,
        DatabaseError: status.HTTP_500_INTERNAL_SERVER_ERROR,
    }
    
    # Get the appropriate status code
    status_code = status_code_map.get(type(exc), status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    # Get exception type name
    exception_type = type(exc).__name__
    
    # Log the error
    if status_code >= 500:
        logger.error(f"{exception_type}: {str(exc)}", exc_info=True)
    else:
        logger.warning(f"{exception_type}: {str(exc)}")
    
    # Build error response
    error_response = {
        "error": {
            "type": exception_type,
            "message": str(exc)
        }
    }
    
    # Add WWW-Authenticate header for authentication errors
    headers = {}
    if isinstance(exc, AuthenticationError):
        headers["WWW-Authenticate"] = "Bearer"
    
    return JSONResponse(
        status_code=status_code,
        content=error_response,
        headers=headers
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError
) -> JSONResponse:
    """
    Handle Pydantic validation errors from request data.
    
    This handler formats validation errors from FastAPI/Pydantic
    into a consistent error response format.
    
    Args:
        request: The FastAPI request object.
        exc: The validation exception that was raised.
        
    Returns:
        JSONResponse: Formatted validation error response.
    """
    logger.warning(f"Validation error: {exc.errors()}")
    
    # Extract validation error details
    errors = []
    for error in exc.errors():
        field = ".".join(str(loc) for loc in error["loc"] if loc != "body")
        errors.append({
            "field": field,
            "message": error["msg"],
            "type": error["type"]
        })
    
    error_response = {
        "error": {
            "type": "ValidationError",
            "message": "Request validation failed",
            "details": errors
        }
    }
    
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=error_response
    )


async def generic_exception_handler(
    request: Request,
    exc: Exception
) -> JSONResponse:
    """
    Handle unexpected exceptions.
    
    This is a catch-all handler for any exceptions not handled
    by more specific handlers.
    
    Args:
        request: The FastAPI request object.
        exc: The exception that was raised.
        
    Returns:
        JSONResponse: Generic error response.
    """
    logger.error(f"Unexpected error: {str(exc)}", exc_info=True)
    
    error_response = {
        "error": {
            "type": "InternalServerError",
            "message": "An unexpected error occurred"
        }
    }
    
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response
    )


def register_exception_handlers(app) -> None:
    """
    Register all exception handlers with the FastAPI application.
    
    This function should be called during application initialization
    to set up consistent error handling.
    
    Args:
        app: The FastAPI application instance.
        
    Usage:
        from fastapi import FastAPI
        from app.api.middleware import register_exception_handlers
        
        app = FastAPI()
        register_exception_handlers(app)
    """
    # Register custom exception handlers
    app.add_exception_handler(OrgServiceException, org_service_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
    
    logger.info("Exception handlers registered")
