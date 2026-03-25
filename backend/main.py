from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import get_settings
from backend.core.logging_config import configure_logging
from backend.database.session import init_db
from backend.routers.auth import router as auth_router
from backend.routers.banking import router as banking_router
from backend.routers.loan import router as loan_router
from backend.routers.rag import router as rag_router
from backend.routers.voice import router as voice_router
from backend.services.rag_service import rag_service


settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    try:
        rag_service.initialize()
    except Exception as exc:  # pragma: no cover
        logger.warning("RAG startup initialization skipped: %s", exc)
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Production-ready AI-powered banking assistant with RAG and voice support.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(banking_router)
app.include_router(loan_router)
app.include_router(rag_router)
app.include_router(voice_router)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "message": "AI-Powered Banking Assistant is running.",
        "version": settings.app_version,
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy"}
