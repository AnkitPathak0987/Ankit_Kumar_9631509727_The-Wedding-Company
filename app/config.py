"""Configuration management for the Organization Management Service.

This module provides configuration loading from environment variables using Pydantic.
"""

from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings loaded from environment variables.
    
    All settings can be configured via environment variables or .env file.
    """
    
    # Database Configuration
    mongodb_url: str
    database_name: str = "org_management"
    
    # JWT Configuration
    jwt_secret_key: str
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # Security Configuration
    bcrypt_rounds: int = 12
    password_min_length: int = 8
    
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings: Optional[Settings] = None


def get_settings() -> Settings:
    """Get or create the global settings instance.
    
    Returns:
        Settings: The application settings instance.
    """
    global settings
    if settings is None:
        settings = Settings()
    return settings
