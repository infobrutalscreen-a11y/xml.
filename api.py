import os
import logging
from fastapi import FastAPI, UploadFile, File, Request, Header, HTTPException
from fastapi.responses import HTMLResponse, Response, JSONResponse
from fastapi.templating import Jinja2Templates

from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from starlette.responses import PlainTextResponse

from formats.parser import parse_cars
from formats.factory import get_formatter

from logging_config import get_logger


API_KEY = os.getenv("API_KEY", "supersecretkey123")
REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")

logger = get_logger("feed_converter.api")

templates = Jinja2Templates(directory="templates")


def error_response(message: str, code: str = "error", status_code: int = 400):
    """Standardized error payload"""
    return JSONResponse(status_code=status_code, content={
        "status": "error",
        "message": message,
        "code": code,
    })


def api_key_or_ip(request: Request) -> str:
    """
    Ключ для лимитов API: если есть X-API-Key — лимитируем по нему,
    иначе — по IP.
    """
    key = request.headers.get("X-API-Key")
    if key:
        return f"key:{key}"
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=REDIS_URL,
)

app = FastAPI(title="Feed Converter API")
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    # Единый ответ 429 (стандартизированный)
    logger.warning("rate limit exceeded", extra={"path": request.url.path})
    return error_response("Rate limit exceeded", code="RATE_LIMIT", status_code=429)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning("http exception", extra={"status_code": exc.status_code, "detail": exc.detail, "path": request.url.path})
    return error_response(str(exc.detail), code=f"HTTP_{exc.status_code}", status_code=exc.status_code)


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception", exc_info=exc, extra={"path": request.url.path})
    return error_response("Internal server error", code="INTERNAL", status_code=500)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health():
    return {"status": "ok"}


def _build_download_response(result: str, format: str) -> Response:
    content_type = "application/xml"
    filename = f"feed.{format}.xml"

    if format == "yml":
        filename = "feed.yml"
        content_type = "application/x-yaml"

    return Response(
        content=result,
        media_type=content_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


# ---------------------------
# WEB (без ключа)
# ---------------------------
@app.post("/web/convert")
@limiter.limit("2/second")  # лимит на веб по IP
async def web_convert_feed(
    request: Request,
    file: UploadFile = File(...),
    format: str = "yml",
):
    xml_bytes = await file.read()
    cars = parse_cars(xml_bytes)
    formatter = get_formatter(format)
    result = formatter.render(cars)
    return _build_download_response(result, format)


# ---------------------------
# API (с ключом)
# ---------------------------
@app.post("/api/v1/convert")
@limiter.limit("60/minute", key_func=api_key_or_ip)  # лимит на API по ключу
async def api_convert_feed(
    request: Request,
    file: UploadFile = File(...),
    format: str = "yml",
    x_api_key: str = Header(...),
):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")

    xml_bytes = await file.read()
    cars = parse_cars(xml_bytes)
    formatter = get_formatter(format)
    result = formatter.render(cars)
    return _build_download_response(result, format)


@app.post("/api/v1/convert/json")
@limiter.limit("60/minute", key_func=api_key_or_ip)
async def api_convert_feed_json(
    request: Request,
    file: UploadFile = File(...),
    format: str = "yml",
    x_api_key: str = Header(...),
):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API key")

    try:
        xml_bytes = await file.read()
        cars = parse_cars(xml_bytes)
        formatter = get_formatter(format)
        result = formatter.render(cars)

        return {
            "status": "ok",
            "format": format,
            "items": len(cars),
            "content": result
        }

    except Exception as e:
        logger.exception("Error converting feed to json", exc_info=e)
        return error_response(str(e), code="CONVERT_ERROR", status_code=400)
