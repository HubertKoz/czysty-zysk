"""
Kontroler dla prognozy i historii PM2.5.
Prognoza: CAMS (Open-Meteo) + opcjonalnie dane pogodowe.
Historia: GIOŚ (blisko stacji) lub CAMS.
"""

import logging

from src.config import settings
from src.services.gios import fetch_gios_pm25_history

logger = logging.getLogger(__name__)


async def get_location_forecast_controller(
    lat: float, lon: float, horizon: int, include_ai: bool
) -> dict:
    """Prognoza jakości powietrza — CAMS zawsze, bez modeli ML."""
    from src.controllers.weather import (
        get_location_aq_forecast_controller,
        get_location_weather_forecast_controller,
    )

    cams_forecast = []
    weather = None

    try:
        cams_forecast = await get_location_aq_forecast_controller(lat, lon, horizon)
    except Exception:
        pass

    try:
        weather = await get_location_weather_forecast_controller(lat, lon, limit=48)
    except Exception:
        pass

    return {
        "location": {"lat": lat, "lon": lon},
        "cams_forecast": cams_forecast,
        "ai_forecast": None,
        "weather": weather,
    }


async def get_location_history_controller(lat: float, lon: float, days: int) -> dict:
    """Historia PM2.5 — GIOŚ (blisko stacji, z cache) lub CAMS."""
    from src.controllers.weather import get_historical_aq_controller

    dist_to_ns = ((lat - settings.ns_lat) ** 2 + (lon - settings.ns_lon) ** 2) ** 0.5 * 111
    if dist_to_ns < 10:
        try:
            df = await fetch_gios_pm25_history(days=days)
            if not df.empty:
                time_col = "time" if "time" in df.columns else "date"
                return {
                    "source": "GIOŚ stacja Nadbrzeżna",
                    "data": df.rename(columns={time_col: "time"})
                            .assign(time=lambda d: d["time"].dt.strftime("%Y-%m-%dT%H:%M:%S"))
                            .to_dict(orient="records"),
                }
        except Exception:
            pass

    data = await get_historical_aq_controller(lat, lon, days=days)
    return {
        "source": "Open-Meteo CAMS (model, ~11km rozdzielczość)",
        "data": data,
    }
