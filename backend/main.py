"""
SmogAtlas — FastAPI Backend

Uruchomienie:
    cd smog-atlas/backend
    pip install -r requirements.txt
    uvicorn main:app --reload --port 8000

Dokumentacja API: http://localhost:8000/docs
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging
import asyncio

from src.api.v1 import v1_router
from src.services.sync_service import run_full_sync

# Konfiguracja logowania dla głównego modułu
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="SmogAtlas API",
    description="API do analizy jakości powietrza — Nowy Sącz",
    version="1.0.0",
)

# CORS — pozwól frontendowi (Vite dev server) na localhost:5173
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Zezwalaj na połączenia ze wszystkich adresów w sieci lokalnej
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rejestracja głównego routera API v1
app.include_router(v1_router, prefix="/api/v1")

# Zachowanie kompatybilności wstecznej dla ścieżki /api
app.include_router(v1_router, prefix="/api")


async def async_hourly_sync_loop():
    """
    Cykliczne zadanie w tle: pobiera świeże dane co godzinę.
    """
    logger.info("Uruchomiono pętlę roboczą synchronizacji danych w tle...")
    # Odczekaj krótki czas po starcie uvicorna, aby dać aplikacji pełny rozruch
    await asyncio.sleep(5)
    while True:
        try:
            logger.info("Wyzwalanie cyklicznego pobierania i synchronizacji danych (GIOŚ, Airly, Open-Meteo)...")
            await run_full_sync()
        except Exception as e:
            logger.error("Błąd podczas cyklicznej synchronizacji danych: %s", e)
        # Zaśnij na 1 godzinę (3600 sekund)
        await asyncio.sleep(3600)


@app.on_event("startup")
async def startup_event():
    # Tworzymy nieblokujące zadanie cykliczne w pętli zdarzeń asyncio
    asyncio.create_task(async_hourly_sync_loop())
    logger.info("Zadanie synchronizacji godzinnej zostało pomyślnie wpięte do startupu FastAPI.")


@app.get("/")
async def root():
    return {
        "name": "SmogAtlas API",
        "docs": "/docs",
        "endpoints": {
            "forecast":  "/api/forecast/pm25",
            "causal":    "/api/causal/analysis",
            "location":  "/api/location/current",
        },
    }


@app.get("/api/health")
async def health():
    """Health check."""
    return {"status": "ok"}
