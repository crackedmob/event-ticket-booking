"""Application factory. Run with: uvicorn app.main:app --reload"""

from fastapi import FastAPI

from app.api import health


def create_app() -> FastAPI:
    """Build the FastAPI app; a factory keeps tests independent of each other."""
    app = FastAPI(title="Event Ticket Booking API")
    app.include_router(health.router)
    return app


app = create_app()
