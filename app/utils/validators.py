"""Input validation utilities for the Organization Management Service.

This module provides reusable validation functions for validating user input
according to the requirements specified in Requirement 7.
"""

import re
from typing import Optional
from email_validator import validate_email, EmailNotValidError
from app.services.exceptions import ValidationError


def validate_required_field(field_name: str, value: Optional[str]) -> str:
    """Validate that a required field is present and non-empty.
    
    Validates Requirement 7.1: Required fields must be present and non-empty.
    
    Args:
        field_name: The name of the field being validated (for error messages)
        value: The value to validate
        
    Returns:
        str: The validated value (stripped of whitespace)
        
    Raises:
        ValidationError: If the field is None, empty, or contains only whitespace
    """
    if value is None:
        raise ValidationError(f"{field_name} is required")
    
    if not isinstance(value, str):
        raise ValidationError(f"{field_name} must be a string")
    
    stripped_value = value.strip()
    if not stripped_value:
        raise ValidationError(f"{field_name} cannot be empty")
    
    return stripped_value


def validate_email_format(email: str) -> str:
    """Validate that an email follows standard email format.
    
    Validates Requirement 7.2: Email must follow standard email format (RFC 5322).
    
    Args:
        email: The email address to validate
        
    Returns:
        str: The normalized email address
        
    Raises:
        ValidationError: If the email format is invalid
    """
    try:
        # Validate and normalize the email
        validated = validate_email(email, check_deliverability=False)
        return validated.normalized
    except EmailNotValidError as e:
        raise ValidationError(f"Invalid email format: {str(e)}")


def validate_organization_name(org_name: str) -> str:
    """Validate that organization name contains only allowed characters.
    
    Validates Requirement 7.3: Organization name must contain only alphanumeric
    characters and underscores to ensure safe MongoDB collection naming.
    
    MongoDB collection names have restrictions:
    - Cannot contain special characters like $, ., /, \\, spaces, null characters
    - Must be valid UTF-8
    - Should be limited in length
    
    Args:
        org_name: The organization name to validate
        
    Returns:
        str: The validated organization name
        
    Raises:
        ValidationError: If the organization name contains invalid characters
    """
    # First validate it's not empty
    validated_name = validate_required_field("organization_name", org_name)
    
    # Check length constraints
    if len(validated_name) > 100:
        raise ValidationError("Organization name must not exceed 100 characters")
    
    # Check for allowed characters only (alphanumeric and underscore)
    if not re.match(r'^[a-zA-Z0-9_]+$', validated_name):
        raise ValidationError(
            "Organization name must contain only alphanumeric characters and underscores"
        )
    
    return validated_name


def validate_password_strength(password: str, min_length: int = 8) -> str:
    """Validate password meets minimum strength requirements.
    
    Validates Requirement 7.1: Password must meet minimum length requirements.
    
    Args:
        password: The password to validate
        min_length: Minimum required password length (default: 8)
        
    Returns:
        str: The validated password
        
    Raises:
        ValidationError: If the password doesn't meet strength requirements
    """
    # Validate it's not empty
    if password is None:
        raise ValidationError("Password is required")
    
    if not isinstance(password, str):
        raise ValidationError("Password must be a string")
    
    # Check minimum length
    if len(password) < min_length:
        raise ValidationError(f"Password must be at least {min_length} characters long")
    
    return password


def validate_create_org_request(organization_name: str, email: str, password: str, 
                                 password_min_length: int = 8) -> tuple[str, str, str]:
    """Validate all fields for a create organization request.
    
    Validates Requirements 7.1, 7.2, 7.3 for organization creation.
    
    Args:
        organization_name: The organization name to validate
        email: The email address to validate
        password: The password to validate
        password_min_length: Minimum password length (default: 8)
        
    Returns:
        tuple: (validated_org_name, validated_email, validated_password)
        
    Raises:
        ValidationError: If any validation fails
    """
    validated_org_name = validate_organization_name(organization_name)
    validated_email = validate_email_format(email)
    validated_password = validate_password_strength(password, password_min_length)
    
    return validated_org_name, validated_email, validated_password
