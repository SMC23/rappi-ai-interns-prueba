"""App FastAPI. Ejecutar desde backend/:  uvicorn app.main:app --reload"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import config
from .data_loader import get_df
from .routers import chat, data
from .schemas import MAX_MESSAGE_CHARS

log = logging.getLogger("uvicorn.error")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    df = get_df()  # falla al arrancar si el CSV no carga: mejor enterarse ya
    print(f"[ok] {config.CSV_PATH.name}: {len(df)} filas, {len(df.columns)} columnas")
    if not config.GEMINI_API_KEY:
        print("[aviso] GEMINI_API_KEY vacía: /api/chat y /api/insights devolverán 503")
    yield


app = FastAPI(title="Rappi AI Case", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"]
)
app.include_router(data.router)
app.include_router(chat.router)


@app.exception_handler(RequestValidationError)
async def validation_error(_req: Request, exc: RequestValidationError):
    """Entrada inválida: mensaje claro en español, sin el detalle interno de Pydantic."""
    log.info("Validación fallida: %s", exc.errors())
    fields = {str(e["loc"][-1]) for e in exc.errors()}
    if "message" in fields:
        msg = f"El mensaje no puede estar vacío ni superar {MAX_MESSAGE_CHARS} caracteres."
    else:
        msg = "La solicitud no es válida."
    return JSONResponse(status_code=422, content={"detail": msg})


@app.exception_handler(Exception)
async def unhandled_error(req: Request, exc: Exception):
    """Cualquier error no previsto: traza completa al log, mensaje genérico al usuario."""
    log.exception("Error no controlado en %s %s", req.method, req.url.path)
    return JSONResponse(status_code=500, content={"detail": "Error interno del servidor. Intenta de nuevo."})


@app.get("/api/health")
def health():
    df = get_df()
    return {
        "status": "ok",
        "rows": len(df),
        "source": config.CSV_PATH.name,
        "model": config.GEMINI_MODEL,
        "gemini_configured": bool(config.GEMINI_API_KEY),
    }
