"""Application factory. Run with: uvicorn app.main:app --reload"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import auth, bookings, events, health
from app.db.init_db import init_db
from app.db.session import get_engine


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Make sure the tables exist before the first request."""
    init_db(get_engine())
    yield


def create_app() -> FastAPI:
    """Build the FastAPI app; a factory keeps tests independent of each other."""
    app = FastAPI(title="Event Ticket Booking API", lifespan=lifespan)
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(events.router)
    app.include_router(bookings.router)
    return app


app = create_app()
