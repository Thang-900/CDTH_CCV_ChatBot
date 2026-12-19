from __future__ import annotations

import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers import admin_router, auth_router, interrogation_router, session_router
from schemas.common import ErrorBody, ErrorCode, ErrorResponse
from services.interrogation_service import ServiceError

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Detective Interrogation AI Backend",
    version="1.0.0",
    description="Backend thẩm vấn trinh thám tích hợp OCC Emotion Engine & Groq LLM.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Thu hẹp domain khi deploy production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------
# Global Exception Handlers (Chuẩn hóa ErrorResponse cho Unity)
# ------------------------------------------------------------


@app.exception_handler(ServiceError)
async def service_error_handler(
    request: Request, exc: ServiceError
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorBody(
            code=exc.code,
            message=exc.message,
            details=exc.details,
        )
    )
    return JSONResponse(
        status_code=exc.http_status,
        content=body.model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    body = ErrorResponse(
        error=ErrorBody(
            code=ErrorCode.VALIDATION_ERROR,
            message="Dữ liệu request không hợp lệ.",
            details={"errors": exc.errors()},
        )
    )
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=body.model_dump(),
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    logger.exception("Unhandled server error: %s", exc)
    body = ErrorResponse(
        error=ErrorBody(
            code=ErrorCode.INTERNAL_ERROR,
            message="Đã xảy ra lỗi hệ thống nội bộ.",
        )
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=body.model_dump(),
    )


# ------------------------------------------------------------
# Healthcheck & API Routers
# ------------------------------------------------------------


@app.get("/health", tags=["System"])
def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(session_router, prefix="/api/v1")
app.include_router(interrogation_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")