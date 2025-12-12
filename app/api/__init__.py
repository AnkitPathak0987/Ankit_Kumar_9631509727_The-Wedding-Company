"""API layer with routes and dependencies"""

from app.api.dependencies import get_db, get_current_admin, oauth2_scheme
from app.api.middleware import register_exception_handlers

__all__ = [
    "get_db",
    "get_current_admin",
    "oauth2_scheme",
    "register_exception_handlers"
]
