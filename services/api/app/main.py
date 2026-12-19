import asyncio
import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.perception.cache import shared_cache
from app.perception.config import load_settings
from app.routes import health, match
from app.routes.pipeline import warm_up
from app.sessions.store import shared_store

DEFAULT_WEB_ORIGIN = "http://localhost:3000"


async def sweep_expired() -> None:
    while True:
        await asyncio.sleep(load_settings().sweep_seconds)
        shared_store().purge()
        shared_cache().purge()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    warm_up()
    sweeper = asyncio.create_task(sweep_expired())
    yield
    sweeper.cancel()


def web_origins() -> list[str]:
    value = os.environ.get("WEB_ORIGINS", DEFAULT_WEB_ORIGIN)
    return [origin.strip() for origin in value.split(",") if origin.strip()]


app = FastAPI(title="Jodoh Kerja API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=web_origins(),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)
app.include_router(health.router)
app.include_router(match.router)
