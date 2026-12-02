"""Top-level API v1 router."""

from fastapi import APIRouter

from app.api.auth import router as auth_router
from app.api.investigate import router as investigate_router
from app.services.ai.router import router as ai_router
from app.services.identity.router import router as identity_router
from app.services.location.router import router as location_router
from app.services.osint.router import router as osint_router

api_router = APIRouter()
api_router.include_router(auth_router)
api_router.include_router(identity_router)
api_router.include_router(location_router)
api_router.include_router(osint_router)
api_router.include_router(ai_router)
api_router.include_router(investigate_router)
