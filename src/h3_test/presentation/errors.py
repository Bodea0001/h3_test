from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

import exceptions as app_exc


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(app_exc.Wrongness, wrongness_exception_handler)


async def wrongness_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    if not isinstance(exc, app_exc.Wrongness):
        raise exc

    return JSONResponse(
        status_code=422,
        content={"detail": str(exc)},
    )
