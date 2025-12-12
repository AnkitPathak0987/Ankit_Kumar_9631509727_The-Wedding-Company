"""
Custom exceptions for the Organization Management Service.

This module defines the exception hierarchy for handling various error
conditions throughout the application.
"""


class OrgServiceException(Exception):
    """
    Base exception for all service errors.
    
    All custom exceptions in the Organization Management Service
    should inherit from this base class.
    """
    pass


class ValidationError(OrgServiceException):
    """
    Raised when input validation fails.
    
    This exception is raised when request data does not meet validation
    requirements such as missing fields, invalid formats, or constraint
    violations.
    """
    pass


class DuplicateOrganizationError(OrgServiceException):
    """
    Raised when organization name already exists.
    
    This exception is raised when attempting to create an organization
    with a name that is already in use in the Master Database.
    """
    pass


class OrganizationNotFoundError(OrgServiceException):
    """
    Raised when organization doesn't exist.
    
    This exception is raised when attempting to retrieve, update, or
    delete an organization that cannot be found in the Master Database.
    """
    pass


class AuthenticationError(OrgServiceException):
    """
    Raised when authentication fails.
    
    This exception is raised when login credentials are invalid or
    when authentication cannot be completed successfully.
    """
    pass


class AuthorizationError(OrgServiceException):
    """
    Raised when user lacks permission.
    
    This exception is raised when an authenticated user attempts to
    perform an action they are not authorized to perform.
    """
    pass


class DatabaseError(OrgServiceException):
    """
    Raised when database operations fail.
    
    This exception is raised when database operations encounter errors
    such as connection failures, query errors, or data integrity issues.
    """
    pass
