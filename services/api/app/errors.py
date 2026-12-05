from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ApiError(RuntimeError):
    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}


def error_payload(request: Request, code: str, message: str, details: Any = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details or {},
            "request_id": getattr(request.state, "request_id", None),
        }
    }


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_payload(request, exc.code, exc.message, exc.details),
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    issues = []
    for raw in exc.errors():
        issue = {key: value for key, value in raw.items() if key not in {"input", "url", "ctx"}}
        if raw.get("ctx"):
            issue["context"] = {key: str(value) for key, value in raw["ctx"].items()}
        issues.append(issue)
    return JSONResponse(
        status_code=422,
        content=error_payload(
            request,
            "validation_error",
            "The request did not satisfy the API contract.",
            {"issues": issues},
        ),
    )
