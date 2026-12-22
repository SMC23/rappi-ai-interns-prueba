"""Configuración leída de variables de entorno (backend/.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BACKEND_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash").strip()  # vacío = sin respaldo

_csv = os.getenv("CSV_PATH", "data/sample.csv").strip()
CSV_PATH = Path(_csv) if Path(_csv).is_absolute() else BACKEND_DIR / _csv

MAX_AGENT_STEPS = int(os.getenv("MAX_AGENT_STEPS", "6"))
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")
