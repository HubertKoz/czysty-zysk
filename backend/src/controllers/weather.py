"""
Kontroler biznesowy dla danych pogodowych i meteorologicznych (Open-Meteo).
"""

from src.services import openmeteo

PM25_LEVELS = [
    (0,    12,   "Bardzo dobra", "#00e400", "Świetny dzień na aktywność na zewnątrz."),
    (12,   35,   "Dobra",        "#ffff00", "Jakość powietrza dopuszczalna. Wyjątkowo wrażliwe osoby mogą odczuwać dyskomfort."),
    (35,   55,   "Umiarkowana",  "#ff7e00", "Osoby wrażliwe (dzieci, seniorzy, astmatycy) powinny ograniczyć aktywność na zewnątrz."),
    (55,   150,  "Zła",          "#ff0000", "Każdy może odczuwać skutki. Unikaj długotrwałego wysiłku fizycznego na zewnątrz."),
    (150,  9999, "Bardzo zła",   "#8f3f97", "Zagrożenie zdrowotne dla wszystkich. Zostań w domu, zamknij okna."),
]


def classify_pm25(value: float | None) -> dict:
    """Klasyfikuje jakość powietrza na podstawie stężenia PM2.5."""
    if value is None:
        return {"level": "Brak danych", "color": "#cccccc", "advice": "Brak danych pomiarowych."}
    for lo, hi, level, color, advice in PM25_LEVELS:
        if lo <= value < hi:
            return {"level": level, "color": color, "advice": advice, "value": round(value, 1)}
    return {"level": "Bardzo zła", "color": "#8f3f97", "advice": PM25_LEVELS[-1][4], "value": round(value, 1)}


async def get_historical_aq_controller(lat: float, lon: float, days: int = 90):
    """Pobiera historyczne dane jakości powietrza (CAMS) z Open-Meteo. Cache 24h."""
    from src.models.database import get_cached_api_response, save_cached_api_response

    cache_key = f"cams_history_{round(lat, 3)}_{round(lon, 3)}_{days}"
    cached = get_cached_api_response(cache_key, max_age_seconds=86400)
    if cached is not None:
        return cached

    df = await openmeteo.fetch_openmeteo_aq_history(lat, lon, days=days)
    result = df.assign(time=df["time"].dt.strftime("%Y-%m-%dT%H:%M:%S")).to_dict(orient="records")
    if result:
        save_cached_api_response(cache_key, result)
    return result


async def get_location_weather_forecast_controller(lat: float, lon: float, limit: int = 48) -> list[dict]:
    """Pobiera i formatuje prognozę pogody. Cache 1h."""
    from src.models.database import get_cached_api_response, save_cached_api_response

    cache_key = f"weather_forecast_{round(lat, 3)}_{round(lon, 3)}_{limit}"
    cached = get_cached_api_response(cache_key, max_age_seconds=3600)
    if cached is not None:
        return cached

    df = await openmeteo.fetch_openmeteo_weather_forecast(lat, lon)
    weather = []
    if not df.empty:
        for _, row in df.head(limit).iterrows():
            weather.append({
                "time":          row["time"].isoformat(),
                "temperature":   round(float(row.get("temperature_2m") or 0), 1),
                "windspeed":     round(float(row.get("windspeed_10m") or 0), 1),
                "winddirection": round(float(row.get("winddirection_10m") or 0), 0),
                "pressure":      round(float(row.get("surface_pressure") or 0), 0),
                "humidity":      round(float(row.get("relativehumidity_2m") or 0), 0),
            })
    if weather:
        save_cached_api_response(cache_key, weather)
    return weather


async def get_location_aq_forecast_controller(lat: float, lon: float, horizon: int) -> list[dict]:
    """
    Pobiera i formatuje prognozę zanieczyszczeń CAMS dla widoków lokalizacji.
    Wyniki cachowane w SQLite api_cache przez 1 godzinę.
    """
    from src.models.database import get_cached_api_response, save_cached_api_response

    cache_key = f"cams_forecast_{round(lat, 3)}_{round(lon, 3)}_{horizon}"
    cached = get_cached_api_response(cache_key, max_age_seconds=3600)
    if cached is not None:
        return cached

    days = min(horizon // 24 + 1, 5)
    df = await openmeteo.fetch_openmeteo_aq_forecast(lat, lon, days=days)
    cams_forecast = []
    if not df.empty:
        for _, row in df.head(horizon).iterrows():
            pm25 = float(row.get("pm2_5") or 0)
            cams_forecast.append({
                "time": row["time"].isoformat(),
                "pm25": round(pm25, 1),
                "pm10": round(float(row.get("pm10") or 0), 1),
                **classify_pm25(pm25),
            })

    if cams_forecast:
        save_cached_api_response(cache_key, cams_forecast)
    return cams_forecast
