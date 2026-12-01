from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class AppError(Exception):
    def __init__(self, status: int, message: str):
        self.status = status
        self.message = message


class ErrorOut(BaseModel):
    detail: str


# Так ошибка 422 описывается в Swagger
ERROR_422 = {422: {"model": ErrorOut, "description": "Неверные данные"}}


def register(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    def app_error(_: Request, error: AppError) -> JSONResponse:
        return JSONResponse(status_code=error.status, content={"detail": error.message})

    # Присланное значение в ответ не включается: на NaN и битых символах это давало бы 500
    @app.exception_handler(RequestValidationError)
    def bad_request(_: Request, error: RequestValidationError) -> JSONResponse:
        details = [f"{item['loc'][-1]}: {item['msg']}" for item in error.errors()]
        return JSONResponse(status_code=422, content={"detail": "; ".join(details)})
