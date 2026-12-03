from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import settings
from app.api import api_router
from app.database import engine, Base, AsyncSessionLocal
from app.scheduler import workflow_scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting AutoFlow Backend Server...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables verified/created.")

    try:
        await workflow_scheduler.start()
        async with AsyncSessionLocal() as session:
            await workflow_scheduler.sync_all_workflows(session)
        logger.info("Workflow scheduler started and synced.")
    except Exception as e:
        logger.error(f"Failed to start workflow scheduler: {str(e)}")

    yield

    logger.info("Shutting down AutoFlow Backend Server...")
    try:
        await workflow_scheduler.shutdown()
        logger.info("Workflow scheduler shutdown complete.")
    except Exception as e:
        logger.error(f"Error shutting down scheduler: {str(e)}")

    await engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Prompt-Driven Intelligent Workflow Automation System API",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Router
app.include_router(api_router, prefix="/api")


@app.get("/")
async def root():
    return {
        "message": "Welcome to AutoFlow API",
        "docs": "/docs",
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
