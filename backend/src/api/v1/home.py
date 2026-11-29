"""
Panel Główny (HomePage) — routing API v1.

Zasada: ZERO logiki biznesowej w tym pliku.
Każdy endpoint deleguje do odpowiedniego kontrolera:
  - src.controllers.location   → /location/current, /location/time-machine
  - src.controllers.smog       → /location/forecast, /location/history
  - src.controllers.stations   → /location/map-sensors
  - src.models.enhancement     → /enhance/pollution-map
"""

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Query

from src.config import settings
from src.controllers.location import (
    get_current_air_quality_controller,
    get_time_machine_controller,
    get_weekly_comparison_controller,
)
from src.controllers.smog import (
    get_location_forecast_controller,
    get_location_history_controller,
)
from src.controllers.stations import get_merged_stations_controller
from src.models.enhancement import compute_enhanced_grid, NS_BBOX

logger = logging.getLogger(__name__)


# ══════════════════════════════════════════════════════════════════════════════
# /location
# ══════════════════════════════════════════════════════════════════════════════

location_router = APIRouter(prefix="/location", tags=["home — lokalizacja"])


@location_router.get("/current")
async def get_current_location_data(
    lat: float = Query(default=settings.ns_lat),
    lon: float = Query(default=settings.ns_lon),
):
    """Aktualny stan jakości powietrza — GIOŚ > Airly > CAMS."""
    return await get_current_air_quality_controller(lat, lon)


@location_router.get("/forecast")
async def get_location_forecast(
    lat: float = Query(default=settings.ns_lat),
    lon: float = Query(default=settings.ns_lon),
    horizon: int = Query(default=48, ge=1, le=120),
    include_ai: bool = Query(default=True),
):
    """Prognoza jakości powietrza — CAMS + AI (gdy blisko stacji GIOŚ)."""
    return await get_location_forecast_controller(lat, lon, horizon, include_ai)


@location_router.get("/history")
async def get_location_history(
    lat: float = Query(default=settings.ns_lat),
    lon: float = Query(default=settings.ns_lon),
    days: int = Query(default=30, ge=1, le=365),
):
    """Historia PM2.5 — GIOŚ (blisko stacji) lub Open-Meteo CAMS."""
    try:
        return await get_location_history_controller(lat, lon, days)
    except Exception as e:
        raise HTTPException(503, str(e))


@location_router.get("/map-sensors")
async def get_map_sensors(
    lat: float = Query(default=settings.ns_lat),
    lon: float = Query(default=settings.ns_lon),
    radius_km: float = Query(default=10.0),
):
    """Czujniki w pobliżu — GIOŚ + Airly."""
    return await get_merged_stations_controller(lat=lat, lon=lon, max_distance_km=radius_km)


@location_router.get("/time-machine")
async def get_time_machine_comparison(
    lat: float = Query(default=settings.ns_lat),
    lon: float = Query(default=settings.ns_lon),
    year_offset: int = Query(default=5, ge=1, le=20),
):
    """Wehikuł Czasu — porównanie warunków pogodowych i PM2.5 między latami."""
    return await get_time_machine_controller(lat, lon, year_offset)


@location_router.get("/weekly-comparison")
async def get_weekly_comparison(
    lat: float = Query(default=settings.ns_lat),
    lon: float = Query(default=settings.ns_lon),
    year_offset: int = Query(default=5, ge=1, le=20),
):
    """Godzinowe serie PM2.5/PM10 — ostatni tydzień vs ten sam tydzień X lat temu."""
    return await get_weekly_comparison_controller(lat, lon, year_offset)


# ══════════════════════════════════════════════════════════════════════════════
# /enhance
# ══════════════════════════════════════════════════════════════════════════════

enhance_router = APIRouter(prefix="/enhance", tags=["home — tryb Enhance"])


@enhance_router.get("/pollution-map")
async def get_pollution_map(
    rows: int = Query(default=35, ge=10, le=80),
    cols: int = Query(default=40, ge=10, le=80),
    pollutant: str = Query(default="both", description="'pm25' | 'pm10' | 'both'"),
    lat_min: Optional[float] = Query(default=None),
    lat_max: Optional[float] = Query(default=None),
    lon_min: Optional[float] = Query(default=None),
    lon_max: Optional[float] = Query(default=None),
):
    """Siatka interpolowanych wartości PM (Wind-Adjusted IDW) dla trybu Enhance."""
    bbox = dict(NS_BBOX)
    if lat_min is not None: bbox["lat_min"] = lat_min
    if lat_max is not None: bbox["lat_max"] = lat_max
    if lon_min is not None: bbox["lon_min"] = lon_min
    if lon_max is not None: bbox["lon_max"] = lon_max

    if bbox["lat_min"] >= bbox["lat_max"] or bbox["lon_min"] >= bbox["lon_max"]:
        raise HTTPException(400, "Nieprawidłowy bounding box")

    grid = await compute_enhanced_grid(grid_rows=rows, grid_cols=cols, bbox=bbox)

    result: dict = {
        "bbox": grid.bbox,
        "grid_shape": {"rows": grid.grid_shape[0], "cols": grid.grid_shape[1]},
        "lats": grid.lats, "lons": grid.lons, "confidence": grid.confidence,
        "wind": {
            "speed_ms": grid.wind.speed_ms, "direction_deg": grid.wind.direction_deg,
            "temperature_c": grid.wind.temperature_c, "humidity_pct": grid.wind.humidity_pct,
            "source": grid.wind.source,
        },
        "stations": [
            {"station_id": s.station_id, "name": s.name, "lat": s.lat, "lon": s.lon,
             "pm25": s.pm25, "pm10": s.pm10, "source": s.source}
            for s in grid.stations
        ],
        "algorithm": grid.algorithm,
        "reference": "Han et al. (2023) — ML for Urban Air Quality Analytics, Section 4.1.1",
    }
    if pollutant in ("pm25", "both"): result["pm25"] = grid.pm25
    if pollutant in ("pm10", "both"): result["pm10"] = grid.pm10
    return result


