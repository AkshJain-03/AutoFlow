from fastapi import APIRouter
from app.api.auth import router as auth_router
from app.api.health import router as health_router
from app.api.workflows import router as workflows_router
from app.api.executions import router as executions_router
from app.api.prompts import router as prompts_router
from app.api.analytics import router as analytics_router

api_router = APIRouter()
api_router.include_router(health_router, prefix="/health", tags=["Health"])
api_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_router.include_router(workflows_router, prefix="/workflows", tags=["Workflows"])
api_router.include_router(executions_router, prefix="", tags=["Executions"])
api_router.include_router(prompts_router, prefix="/prompts", tags=["Prompts"])
api_router.include_router(analytics_router, prefix="/analytics", tags=["Analytics"])

