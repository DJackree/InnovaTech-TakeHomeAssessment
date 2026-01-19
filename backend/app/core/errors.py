from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse

try:
    from pymongo.errors import PyMongoError
except Exception:  # pragma: no cover
    PyMongoError = Exception  # type: ignore


def register_error_handlers(app) -> None:
    """
    Register global exception handlers.

    Goal: avoid leaking stack traces to clients and return a stable error shape.
    """

    @app.exception_handler(PyMongoError)  # type: ignore[arg-type]
    async def _mongo_error_handler(_: Request, __: Exception):
        # DB connectivity issues should not show as 500 to clients.
        return JSONResponse(
            status_code=503,
            content={
                "error": "database_unavailable",
                "message": "Database is unavailable. Please try again.",
            },
        )

