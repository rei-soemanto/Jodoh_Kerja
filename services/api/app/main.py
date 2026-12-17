import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import health, match
from app.routes.pipeline import warm_up

DEFAULT_WEB_ORIGIN = "http://localhost:3000"


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    warm_up()
    yield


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
