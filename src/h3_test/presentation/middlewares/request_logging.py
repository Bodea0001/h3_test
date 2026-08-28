from logging import ERROR, INFO, getLogger
from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from presentation.request_context import get_request_id


logger = getLogger(__name__)


class RequestLoggingMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self._app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return

        started_at = perf_counter()
        status_code = 500

        async def capture_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self._app(scope, receive, capture_status)
        finally:
            duration_ms = (perf_counter() - started_at) * 1_000
            logger.log(
                ERROR if status_code >= 500 else INFO,
                "event=http_request_completed request_id=%s method=%s path=%s "
                "status_code=%d duration_ms=%.3f",
                get_request_id() or "unknown",
                scope["method"],
                scope["path"],
                status_code,
                duration_ms,
            )
