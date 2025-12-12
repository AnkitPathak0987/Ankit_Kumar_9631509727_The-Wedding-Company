"""Pytest configuration and shared fixtures"""
import pytest
import os
from unittest.mock import patch


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    """Set up test environment variables"""
    os.environ["MONGODB_URL"] = "mongodb://localhost:27017/test_db"
    os.environ["DATABASE_NAME"] = "test_org_management"
    os.environ["JWT_SECRET_KEY"] = "test_secret_key_for_testing_only"
    os.environ["JWT_ALGORITHM"] = "HS256"
    os.environ["JWT_EXPIRATION_HOURS"] = "24"
    os.environ["BCRYPT_ROUNDS"] = "4"  # Lower rounds for faster tests
    os.environ["PASSWORD_MIN_LENGTH"] = "8"
    
    yield
    
    # Cleanup after all tests
    for key in ["MONGODB_URL", "DATABASE_NAME", "JWT_SECRET_KEY", "JWT_ALGORITHM", 
                "JWT_EXPIRATION_HOURS", "BCRYPT_ROUNDS", "PASSWORD_MIN_LENGTH"]:
        os.environ.pop(key, None)


@pytest.fixture(autouse=True)
def reset_settings():
    """Reset settings singleton between tests"""
    import app.config
    app.config.settings = None
    yield
    app.config.settings = None
