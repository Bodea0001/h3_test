from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from presentation.middlewares.request_context import RequestContextMiddleware
from presentation.middlewares.request_logging import RequestLoggingMiddleware


_created_middlewares = [
    RequestContextMiddleware,
    RequestLoggingMiddleware,
]


def register_middlewares(app: FastAPI):
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(RequestContextMiddleware)


__all__ = ["register_middlewares"]
