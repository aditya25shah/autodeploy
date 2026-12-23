from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    analytics,
    auth,
    deployments,
    github,
    logs,
    pipelines,
    repositories,
    webhooks,
)
from app.api import settings as settings_router
from app.core.config import settings
from app.core.database import init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Automated CI/CD Pipeline & Web Deployment Platform API",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


prefix = settings.API_V1_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(github.router, prefix=prefix)
app.include_router(repositories.router, prefix=prefix)
app.include_router(webhooks.router, prefix=prefix)
app.include_router(pipelines.router, prefix=prefix)
app.include_router(deployments.router, prefix=prefix)
app.include_router(logs.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(settings_router.router, prefix=prefix)
