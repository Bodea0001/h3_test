from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from config import settings
from domain.dataset import H3Dataset


@asynccontextmanager
async def application_lifespan(app: FastAPI) -> AsyncGenerator[None]:
    config = settings.dataset
    app.state.dataset = H3Dataset(
        latitude=config.latitude,
        longitude=config.longitude,
        radius=config.radius,
        resolution=config.resolution,
    )

    yield
