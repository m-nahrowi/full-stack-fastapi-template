from fastapi import APIRouter

from app.api.routes import items, login, private, users, utils
from app.api.v1.endpoints import activities, pages
from app.core.config import settings

api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)

# Public endpoints
api_router.include_router(activities.router, prefix="/activities", tags=["activities"])
api_router.include_router(pages.router, prefix="/pages", tags=["pages"])

# Admin endpoints
api_router.include_router(activities.router, prefix="/admin/activities", tags=["admin-activities"])
api_router.include_router(pages.router, prefix="/admin/pages", tags=["admin-pages"])


if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
