"""
Service do pobierania danych pogodowych oraz prognoz i historii jakości powietrza z Open-Meteo.
Zaimplementowany na bazie specyfikacji w docs/tools/open_meteo.md.
"""

import httpx
import pandas as pd
import datetime as dt
from typing import Optional, Tuple
from src.config import settings

OPEN_METEO_AQ = "https://air-quality-api.open-meteo.com/v1/air-quality"
OPEN_METEO_FORECAST = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"


async def fetch_openmeteo_aq_forecast(
    lat: float = settings.ns_lat,
    lon: float = settings.ns_lon,
    days: int = 5,
) -> pd.DataFrame:
    """
    Pobiera prognozę jakości powietrza (model CAMS) z Open-Meteo.
    Zwraca DataFrame z godzinowymi prognozami zanieczyszczeń.
    """
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(
            OPEN_METEO_AQ,
            params={
                "latitude": lat,
                "longitude": lon,
                "hourly": "pm10,pm2_5,nitrogen_dioxide,ozone,sulphur_dioxide,carbon_monoxide,dust",
                "timezone": "Europe/Warsaw",
                "forecast_days": days,
            },
        )
        r.raise_for_status()
        data = r.json()

    df = pd.DataFrame(data["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    return df


async def fetch_openmeteo_weather_forecast(
    lat: float = settings.ns_lat,
    lon: float = settings.ns_lon,
) -> pd.DataFrame:
    """
    Pobiera prognozę pogodową z Open-Meteo.
    Zwraca DataFrame z godzinowymi parametrami meteo.
    """
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(
            OPEN_METEO_FORECAST,
            params={
                "latitude": lat,
                "longitude": lon,
                "hourly": (
                    "temperature_2m,windspeed_10m,winddirection_10m,"
                    "surface_pressure,relativehumidity_2m,precipitation,cloudcover"
                ),
                "timezone": "Europe/Warsaw",
                "forecast_days": 7,
            },
        )
        r.raise_for_status()
        data = r.json()

    df = pd.DataFrame(data["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    return df


async def fetch_openmeteo_history(
    lat: float = settings.ns_lat,
    lon: float = settings.ns_lon,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    days: int = 90,
) -> pd.DataFrame:
    """
    Pobiera historyczne dane meteorologiczne ERA5 z Open-Meteo. Cache 24h.
    Zwraca DataFrame z parametrami godzinowymi.
    """
    from src.models.database import get_cached_api_response, save_cached_api_response

    if end_date is None:
        end_date = dt.datetime.now().date().isoformat()
    if start_date is None:
        start_date = (dt.datetime.now().date() - dt.timedelta(days=days)).isoformat()

    cache_key = f"era5_{round(lat, 3)}_{round(lon, 3)}_{start_date}_{end_date}"
    cached = get_cached_api_response(cache_key, max_age_seconds=86400)
    if cached is not None:
        df = pd.DataFrame(cached)
        df["time"] = pd.to_datetime(df["time"])
        return df

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(
            OPEN_METEO_ARCHIVE,
            params={
                "latitude": lat, "longitude": lon,
                "start_date": start_date, "end_date": end_date,
                "hourly": (
                    "temperature_2m,windspeed_10m,winddirection_10m,"
                    "surface_pressure,relativehumidity_2m,precipitation"
                ),
                "timezone": "Europe/Warsaw",
            },
        )
        r.raise_for_status()
        data = r.json()

    df = pd.DataFrame(data["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    if not df.empty:
        save_cached_api_response(cache_key, df.assign(
            time=df["time"].dt.strftime("%Y-%m-%dT%H:%M:%S")
        ).to_dict(orient="records"))
    return df


async def fetch_openmeteo_aq_history(
    lat: float = settings.ns_lat,
    lon: float = settings.ns_lon,
    days: int = 90,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> pd.DataFrame:
    """
    Pobiera historyczne dane jakości powietrza (CAMS reanalysis) z Open-Meteo.
    Zwraca DataFrame z godzinowymi danymi PM2.5 i PM10 — prawdziwe dane modelowe CAMS, nie predykcja ML.
    Obsługuje zarówno ostatnie N dni jak i dowolny zakres dat w przeszłości.
    """
    if end_date is None:
        end_date = dt.datetime.now().date().isoformat()
    if start_date is None:
        start_date = (dt.datetime.now().date() - dt.timedelta(days=days)).isoformat()

    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(
            OPEN_METEO_AQ,
            params={
                "latitude": lat,
                "longitude": lon,
                "hourly": "pm10,pm2_5",
                "timezone": "Europe/Warsaw",
                "start_date": start_date,
                "end_date": end_date,
            },
        )
        r.raise_for_status()
        data = r.json()

    df = pd.DataFrame(data["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    return df


async def fetch_openmeteo_aq_recent(
    lat: float = settings.ns_lat,
    lon: float = settings.ns_lon,
    past_days: int = 7,
) -> pd.DataFrame:
    """
    Pobiera OSTATNIE N dni danych PM z CAMS NRT (Near-Real-Time, lag ~2h).
    Używa past_days — właściwa metoda dla bieżącego tygodnia (archive ma lag 3-5 dni).
    """
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.get(
            OPEN_METEO_AQ,
            params={
                "latitude": lat,
                "longitude": lon,
                "hourly": "pm10,pm2_5",
                "timezone": "Europe/Warsaw",
                "past_days": past_days,
            },
        )
        r.raise_for_status()
        data = r.json()

    df = pd.DataFrame(data["hourly"])
    df["time"] = pd.to_datetime(df["time"])
    # Przycinamy tylko do przeszłości (past_days) — pomijamy ewentualne przyszłe godziny
    now_naive = dt.datetime.now().replace(microsecond=0)
    df = df[df["time"].dt.to_pydatetime() <= now_naive.replace(tzinfo=None)]
    return df.reset_index(drop=True)


async def fetch_openmeteo_current_aq(
    lat: float,
    lon: float,
) -> Tuple[Optional[float], Optional[float]]:
    """
    Pobiera bieżące stężenia PM2.5 i PM10 z Open-Meteo.
    Zwraca krotkę (pm25, pm10).
    """
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(
                OPEN_METEO_AQ,
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "pm2_5,pm10",
                    "timezone": "auto",
                },
            )
            r.raise_for_status()
            data = r.json()
        current = data.get("current", {})
        pm25 = current.get("pm2_5")
        pm10 = current.get("pm10")
        if pm25 is not None:
            pm25 = round(float(pm25), 1)
        if pm10 is not None:
            pm10 = round(float(pm10), 1)
        return pm25, pm10
    except Exception:
        return None, None


async def fetch_openmeteo_current_weather(
    lat: float,
    lon: float,
) -> dict:
    """Pobiera aktualne dane pogodowe z Open-Meteo. Cache 10 min."""
    from src.models.database import get_cached_api_response, save_cached_api_response

    cache_key = f"current_weather_{round(lat, 3)}_{round(lon, 3)}"
    cached = get_cached_api_response(cache_key, max_age_seconds=600)
    if cached is not None:
        return cached

    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(
            OPEN_METEO_FORECAST,
            params={
                "latitude": lat, "longitude": lon,
                "current": "temperature_2m,windspeed_10m,winddirection_10m,relativehumidity_2m",
                "timezone": "Europe/Warsaw",
            },
        )
        r.raise_for_status()
        data = r.json()

    current = data.get("current", {})
    result = {
        "temperature_c":    float(current.get("temperature_2m", 0)),
        "windspeed_kmh":    float(current.get("windspeed_10m", 0)),
        "windspeed_ms":     round(float(current.get("windspeed_10m", 0)) / 3.6, 2),
        "winddirection_deg": float(current.get("winddirection_10m", 0)),
        "humidity_pct":     float(current.get("relativehumidity_2m", 0)),
        "source":           "Open-Meteo",
    }
    save_cached_api_response(cache_key, result)
    return result
