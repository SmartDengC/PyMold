from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from pymold.core.schema import RespResult


class BusinessException(Exception):
    """Domain/business error converted into a uniform RespResult payload."""

    def __init__(self, message: str, code: str = "B0001", status_code: int = 200) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(BusinessException)
    async def business_exception_handler(_request: Request, exc: BusinessException) -> JSONResponse:
        payload = RespResult(code=exc.code, message=exc.message, data=None)
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump(by_alias=True))

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        detail = "; ".join(
            f"{'.'.join(str(p) for p in err.get('loc', []))}: {err.get('msg', '')}"
            for err in errors
        )
        payload = RespResult(
            code="VALIDATION_ERROR",
            message=f"请求参数校验失败: {detail}" if detail else "请求参数校验失败",
            data=errors,
        )
        return JSONResponse(status_code=200, content=payload.model_dump(by_alias=True))

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        payload = RespResult(
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail),
            data=None,
        )
        return JSONResponse(status_code=exc.status_code, content=payload.model_dump(by_alias=True))

    @app.exception_handler(Exception)
    async def generic_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
        payload = RespResult(
            code="INTERNAL_ERROR",
            message=f"服务内部错误: {exc}",
            data=None,
        )
        return JSONResponse(status_code=500, content=payload.model_dump(by_alias=True))
