from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar


REQUEST_ID_HEADER = "X-Request-ID"

_request_id: ContextVar[str | None] = ContextVar("request_id", default=None)


@contextmanager
def bind_request_context(request_id: str) -> Generator[None]:
    token = _request_id.set(request_id)
    try:
        yield
    finally:
        _request_id.reset(token)


def get_request_id() -> str | None:
    return _request_id.get()
