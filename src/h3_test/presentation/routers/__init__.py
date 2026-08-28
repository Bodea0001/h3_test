from fastapi import FastAPI

from presentation.routers.dataset import router as dataset_router


_routers = [
    dataset_router,
]


def register_routers(app: FastAPI):
    for router in _routers:
        app.include_router(router)


__all__ = ["register_routers"]
