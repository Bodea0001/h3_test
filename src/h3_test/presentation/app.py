from fastapi import FastAPI

from presentation.errors import register_exception_handlers
from presentation.routers import register_routers
from presentation.lifespan import application_lifespan
from presentation.middlewares import register_middlewares


def create_app() -> FastAPI:
    app = FastAPI(lifespan=application_lifespan)

    register_routers(app)
    register_middlewares(app)
    register_exception_handlers(app)

    return app
