"""Unit tests for input validation utilities.

Tests validation functions according to Requirements 7.1, 7.2, 7.3.
"""

import pytest
from app.utils.validators import (
    validate_required_field,
    validate_email_format,
    validate_organization_name,
    validate_password_strength,
    validate_create_org_request,
)
from app.services.exceptions import ValidationError


class TestValidateRequiredField:
    """Tests for validate_required_field function (Requirement 7.1)"""
    
    def test_valid_field(self):
        """Test that valid non-empty field passes validation"""
        result = validate_required_field("test_field", "valid_value")
        assert result == "valid_value"
    
    def test_strips_whitespace(self):
        """Test that whitespace is stripped from valid values"""
        result = validate_required_field("test_field", "  valid_value  ")
        assert result == "valid_value"
    
    def test_none_value_raises_error(self):
        """Test that None value raises ValidationError"""
        with pytest.raises(ValidationError, match="test_field is required"):
            validate_required_field("test_field", None)
    
    def test_empty_string_raises_error(self):
        """Test that empty string raises ValidationError"""
        with pytest.raises(ValidationError, match="test_field cannot be empty"):
            validate_required_field("test_field", "")
    
    def test_whitespace_only_raises_error(self):
        """Test that whitespace-only string raises ValidationError"""
        with pytest.raises(ValidationError, match="test_field cannot be empty"):
            validate_required_field("test_field", "   ")
    
    def test_non_string_raises_error(self):
        """Test that non-string value raises ValidationError"""
        with pytest.raises(ValidationError, match="test_field must be a string"):
            validate_required_field("test_field", 123)


class TestValidateEmailFormat:
    """Tests for validate_email_format function (Requirement 7.2)"""
    
    def test_valid_email(self):
        """Test that valid email passes validation"""
        result = validate_email_format("user@example.com")
        assert result == "user@example.com"
    
    def test_valid_email_with_subdomain(self):
        """Test that email with subdomain passes validation"""
        result = validate_email_format("user@mail.example.com")
        assert result == "user@mail.example.com"
    
    def test_valid_email_with_plus(self):
        """Test that email with plus sign passes validation"""
        result = validate_email_format("user+tag@example.com")
        assert result == "user+tag@example.com"
    
    def test_invalid_email_no_at(self):
        """Test that email without @ raises ValidationError"""
        with pytest.raises(ValidationError, match="Invalid email format"):
            validate_email_format("userexample.com")
    
    def test_invalid_email_no_domain(self):
        """Test that email without domain raises ValidationError"""
        with pytest.raises(ValidationError, match="Invalid email format"):
            validate_email_format("user@")
    
    def test_invalid_email_no_local(self):
        """Test that email without local part raises ValidationError"""
        with pytest.raises(ValidationError, match="Invalid email format"):
            validate_email_format("@example.com")
    
    def test_invalid_email_spaces(self):
        """Test that email with spaces raises ValidationError"""
        with pytest.raises(ValidationError, match="Invalid email format"):
            validate_email_format("user name@example.com")


class TestValidateOrganizationName:
    """Tests for validate_organization_name function (Requirement 7.3)"""
    
    def test_valid_alphanumeric_name(self):
        """Test that alphanumeric name passes validation"""
        result = validate_organization_name("acme123")
        assert result == "acme123"
    
    def test_valid_name_with_underscores(self):
        """Test that name with underscores passes validation"""
        result = validate_organization_name("acme_corp_123")
        assert result == "acme_corp_123"
    
    def test_valid_uppercase_name(self):
        """Test that uppercase name passes validation"""
        result = validate_organization_name("ACME_CORP")
        assert result == "ACME_CORP"
    
    def test_valid_mixed_case_name(self):
        """Test that mixed case name passes validation"""
        result = validate_organization_name("Acme_Corp_123")
        assert result == "Acme_Corp_123"
    
    def test_empty_name_raises_error(self):
        """Test that empty name raises ValidationError"""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_organization_name("")
    
    def test_whitespace_only_raises_error(self):
        """Test that whitespace-only name raises ValidationError"""
        with pytest.raises(ValidationError, match="cannot be empty"):
            validate_organization_name("   ")
    
    def test_name_with_spaces_raises_error(self):
        """Test that name with spaces raises ValidationError"""
        with pytest.raises(ValidationError, match="must contain only alphanumeric"):
            validate_organization_name("acme corp")
    
    def test_name_with_hyphen_raises_error(self):
        """Test that name with hyphen raises ValidationError"""
        with pytest.raises(ValidationError, match="must contain only alphanumeric"):
            validate_organization_name("acme-corp")
    
    def test_name_with_special_chars_raises_error(self):
        """Test that name with special characters raises ValidationError"""
        with pytest.raises(ValidationError, match="must contain only alphanumeric"):
            validate_organization_name("acme@corp!")
    
    def test_name_with_dollar_sign_raises_error(self):
        """Test that name with $ raises ValidationError (MongoDB restriction)"""
        with pytest.raises(ValidationError, match="must contain only alphanumeric"):
            validate_organization_name("acme$corp")
    
    def test_name_with_dot_raises_error(self):
        """Test that name with . raises ValidationError (MongoDB restriction)"""
        with pytest.raises(ValidationError, match="must contain only alphanumeric"):
            validate_organization_name("acme.corp")
    
    def test_name_too_long_raises_error(self):
        """Test that name exceeding 100 characters raises ValidationError"""
        long_name = "a" * 101
        with pytest.raises(ValidationError, match="must not exceed 100 characters"):
            validate_organization_name(long_name)
    
    def test_name_exactly_100_chars_passes(self):
        """Test that name with exactly 100 characters passes validation"""
        name_100 = "a" * 100
        result = validate_organization_name(name_100)
        assert result == name_100


class TestValidatePasswordStrength:
    """Tests for validate_password_strength function (Requirement 7.1)"""
    
    def test_valid_password_default_length(self):
        """Test that password meeting default minimum length passes"""
        result = validate_password_strength("password123")
        assert result == "password123"
    
    def test_valid_password_exactly_min_length(self):
        """Test that password with exactly minimum length passes"""
        result = validate_password_strength("12345678")
        assert result == "12345678"
    
    def test_valid_password_custom_min_length(self):
        """Test that password meeting custom minimum length passes"""
        result = validate_password_strength("pass", min_length=4)
        assert result == "pass"
    
    def test_password_too_short_raises_error(self):
        """Test that password shorter than minimum raises ValidationError"""
        with pytest.raises(ValidationError, match="must be at least 8 characters"):
            validate_password_strength("short")
    
    def test_password_too_short_custom_length_raises_error(self):
        """Test that password shorter than custom minimum raises ValidationError"""
        with pytest.raises(ValidationError, match="must be at least 10 characters"):
            validate_password_strength("short", min_length=10)
    
    def test_none_password_raises_error(self):
        """Test that None password raises ValidationError"""
        with pytest.raises(ValidationError, match="Password is required"):
            validate_password_strength(None)
    
    def test_non_string_password_raises_error(self):
        """Test that non-string password raises ValidationError"""
        with pytest.raises(ValidationError, match="Password must be a string"):
            validate_password_strength(12345678)
    
    def test_empty_password_raises_error(self):
        """Test that empty password raises ValidationError"""
        with pytest.raises(ValidationError, match="must be at least 8 characters"):
            validate_password_strength("")


class TestValidateCreateOrgRequest:
    """Tests for validate_create_org_request function (Requirements 7.1, 7.2, 7.3)"""
    
    def test_valid_request(self):
        """Test that valid request passes all validations"""
        org_name, email, password = validate_create_org_request(
            "acme_corp",
            "admin@acme.com",
            "securepass123"
        )
        assert org_name == "acme_corp"
        assert email == "admin@acme.com"
        assert password == "securepass123"
    
    def test_invalid_org_name_raises_error(self):
        """Test that invalid organization name raises ValidationError"""
        with pytest.raises(ValidationError, match="must contain only alphanumeric"):
            validate_create_org_request(
                "acme-corp",
                "admin@acme.com",
                "securepass123"
            )
    
    def test_invalid_email_raises_error(self):
        """Test that invalid email raises ValidationError"""
        with pytest.raises(ValidationError, match="Invalid email format"):
            validate_create_org_request(
                "acme_corp",
                "invalid-email",
                "securepass123"
            )
    
    def test_invalid_password_raises_error(self):
        """Test that invalid password raises ValidationError"""
        with pytest.raises(ValidationError, match="must be at least 8 characters"):
            validate_create_org_request(
                "acme_corp",
                "admin@acme.com",
                "short"
            )
    
    def test_custom_password_length(self):
        """Test that custom password minimum length is respected"""
        org_name, email, password = validate_create_org_request(
            "acme_corp",
            "admin@acme.com",
            "pass1234",
            password_min_length=8
        )
        assert password == "pass1234"
