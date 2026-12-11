"""FastAPI application entrypoint with CORS middleware."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router as nowcaster_router
from app.config import settings


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    application = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Interactive Eurozone HICP Inflation & EUR/USD Nowcaster comparing SARIMA and XGBoost.",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(nowcaster_router)
    return application


app = create_app()
