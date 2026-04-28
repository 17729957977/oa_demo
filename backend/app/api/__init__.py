from fastapi import APIRouter

from app.api import audit, auth, flow_categories, instances, meta, notifications, templates, users

api_router = APIRouter(prefix="/api")
api_router.include_router(audit.router, tags=["audit"])
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/users", tags=["users"])
api_router.include_router(flow_categories.router, prefix="/flow-categories", tags=["flow-categories"])
api_router.include_router(meta.router, prefix="/meta", tags=["meta"])
api_router.include_router(templates.router, prefix="/templates", tags=["templates"])
api_router.include_router(instances.router, prefix="/instances", tags=["instances"])
api_router.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
