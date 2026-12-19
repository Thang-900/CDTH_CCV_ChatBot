from .interrogation_router import router as interrogation_router
from .session_router import router as session_router
from .auth_router import router as auth_router
from .admin_router import router as admin_router

__all__ = [
    "auth_router",
    "admin_router",
    "interrogation_router",
    "session_router",
]