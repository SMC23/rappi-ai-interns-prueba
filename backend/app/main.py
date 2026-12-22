"""App FastAPI. Ejecutar desde backend/:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .data_loader import get_df
from .routers import chat, data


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
