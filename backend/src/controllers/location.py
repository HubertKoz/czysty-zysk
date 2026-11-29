"""
Kontroler biznesowy dla danych lokalizacyjnych — aktualny stan powietrza i Wehikuł Czasu.
Enkapsuluje całą logikę: priorytetyzację źródeł (GIOŚ > Airly > CAMS),
cache TTL, ML predykcję PM2.5 i porównania historyczne.
"""

import logging
from datetime import datetime, timedelta

from src.config import settings
from src.controllers.weather import classify_pm25

logger = logging.getLogger(__name__)

# ── Cache TTL (in-process) ────────────────────────────────────────────────────
_current_cache: dict = {}
_CURRENT_TTL_SECS = 120  # 2 minuty


# ── Aktualny stan jakości powietrza ───────────────────────────────────────────

async def get_current_air_quality_controller(lat: float, lon: float) -> dict:
    """
    Pobiera aktualny stan powietrza dla punktu GPS.
    Priorytet: DB cache (bieżąca godzina) → GIOŚ → Airly → Open-Meteo CAMS.
    """
    from src.services.gios import get_gios_measurements_near_point, fetch_gios_index
    from src.services.airly import get_airly_measurements_near_point
    from src.services.openmeteo import fetch_openmeteo_aq_forecast
    from src.models.database import get_measurement_for_hour, upsert_historical_measurement

    # 1. In-memory cache (2 min) — żeby unikać nawet odczytu z DB przy bardzo częstych requestach
    cache_key = (round(lat, 2), round(lon, 2))
    cached = _current_cache.get(cache_key)
    if cached and (datetime.utcnow() - cached["ts"]).total_seconds() < _CURRENT_TTL_SECS:
        return cached["data"]

    # 2. DB cache — sprawdź czy mamy już dane dla bieżącej godziny (obie wartości muszą być)
    current_hour = datetime.now().strftime("%Y-%m-%d %H:00:00")
    db_row = get_measurement_for_hour(current_hour)
    if db_row and db_row.get("pm25") is not None and db_row.get("pm10") is not None:
        logger.debug("get_current_air_quality: DB cache hit dla %s", current_hour)
        pm25 = db_row["pm25"]
        pm10 = db_row.get("pm10")
        source = db_row.get("source", "db_cache")
        station_name = "Cache DB (GIOŚ)"
        data: dict = {
            "lat": lat, "lon": lon,
            "pm25": pm25, "pm10": pm10,
            "pm25_display": pm25, "pm10_display": pm10,
            "source": source, "station_name": station_name,
            "classification": classify_pm25(pm25),
        }
        _current_cache[cache_key] = {"ts": datetime.utcnow(), "data": data}
        return data

    logger.info("get_current_air_quality: brak w cache, odpytuję API")

    pm25 = None
    pm10 = None
    source = "cams"
    station_name = "Model Open-Meteo CAMS"

    # 3. GIOŚ — stacje referencyjne (promień 30km)
    try:
        gios_stations = await get_gios_measurements_near_point(lat, lon, max_results=1, max_distance_km=30)
        if gios_stations:
            nearest = gios_stations[0]
            if nearest.get("pm25") is not None or nearest.get("pm10") is not None:
                pm25 = nearest.get("pm25")
                pm10 = nearest.get("pm10")
                source = "gios"
                station_name = nearest.get("name") or "Najbliższa stacja GIOŚ"
    except Exception:
        pass

    # 4. Airly — czujniki prywatne (promień 10km)
    if pm25 is None and pm10 is None:
        try:
            airly_sensors = await get_airly_measurements_near_point(lat, lon, max_results=1, max_distance_km=10)
            if airly_sensors:
                nearest = airly_sensors[0]
                if nearest.get("pm25") is not None or nearest.get("pm10") is not None:
                    pm25 = nearest.get("pm25")
                    pm10 = nearest.get("pm10")
                    source = "airly"
                    station_name = nearest.get("name") or "Czujnik Airly"
        except Exception:
            pass

    # 5. Open-Meteo CAMS — ostatni resort (model, ~11km rozdzielczość)
    if pm25 is None and pm10 is None:
        try:
            aq = await fetch_openmeteo_aq_forecast(lat, lon, days=1)
            if not aq.empty:
                row = aq.iloc[0]
                pm25 = float(row.get("pm2_5", 0) or 0)
                pm10 = float(row.get("pm10", 0) or 0)
                source = "openmeteo_cams"
                station_name = "Model Open-Meteo CAMS"
        except Exception:
            pass

    # 6. Zapisz do DB cache jeśli dostaliśmy realne dane
    if pm25 is not None:
        try:
            upsert_historical_measurement({
                "timestamp": current_hour,
                "pm25": pm25,
                "pm10": pm10,
                "source": source,
            })
        except Exception as e:
            logger.warning("Błąd zapisu do DB cache: %s", e)

    data = {
        "lat": lat, "lon": lon,
        "pm25": pm25, "pm10": pm10,
        "pm25_display": pm25, "pm10_display": pm10,
        "source": source, "station_name": station_name,
        "classification": classify_pm25(pm25),
    }

    # Indeks ogólny GIOŚ dla Nowego Sącza (< 15km od centrum)
    dist_to_ns = ((lat - settings.ns_lat) ** 2 + (lon - settings.ns_lon) ** 2) ** 0.5 * 111
    if dist_to_ns < 15:
        try:
            data["gios_index"] = await fetch_gios_index()
        except Exception:
            pass

    _current_cache[cache_key] = {"ts": datetime.utcnow(), "data": data}
    return data


# ── Wehikuł Czasu — porównanie historyczne PM2.5 ──────────────────────────────

async def get_time_machine_controller(lat: float, lon: float, year_offset: int) -> dict:
    """
    Porównuje dane pogodowe i PM2.5 dla: ostatniej doby, N lat temu, 10 lat temu.
    Dane pogodowe: SQLite cache → ERA5 API.
    PM2.5: rzeczywiste odczyty z SQLite (GIOŚ) — brak dla dat historycznych.
    """
    import asyncio
    from src.services.openmeteo import fetch_openmeteo_history
    from src.models.database import get_historical_measurements_range

    async def _day_data(offset: int) -> dict | None:
        target    = datetime.now() - timedelta(days=round(365.25 * offset))
        start_str = target.strftime("%Y-%m-%d 00:00:00")
        end_str   = target.strftime("%Y-%m-%d 23:59:59")

        # 1. SQLite (wypełniany przez sync_service)
        try:
            rows = get_historical_measurements_range(start_str, end_str)
            if len(rows) >= 16:
                temps  = [r["temperature"] for r in rows if r["temperature"] is not None]
                winds  = [r["windspeed"]   for r in rows if r["windspeed"]   is not None]
                presss = [r["pressure"]    for r in rows if r["pressure"]    is not None]
                hums   = [r["humidity"]    for r in rows if r["humidity"]    is not None]
                pm25s  = [r["pm25"]        for r in rows if r["pm25"]        is not None]
                if len(temps) >= 8 and len(winds) >= 8:
                    return {
                        "year":        target.year,
                        "date":        target.date().isoformat(),
                        "temperature": round(sum(temps) / len(temps), 1),
                        "windspeed":   round(sum(winds) / len(winds), 1),
                        "pressure":    round(sum(presss) / len(presss), 0) if presss else None,
                        "humidity":    round(sum(hums)  / len(hums),  0)  if hums   else None,
                        "pm25":        round(sum(pm25s) / len(pm25s), 1)  if pm25s  else None,
                        "cached":      True,
                    }
        except Exception as e:
            logger.warning("time_machine: błąd SQLite offset=%d: %s", offset, e)

        # 2. ERA5 API (cached w api_cache)
        try:
            era5_start = (target - timedelta(days=1)).strftime("%Y-%m-%d")
            era5_end   = target.strftime("%Y-%m-%d")
            df = await fetch_openmeteo_history(lat, lon, start_date=era5_start, end_date=era5_end)
            if not df.empty:
                day = df.tail(24)
                return {
                    "year":        target.year,
                    "date":        target.date().isoformat(),
                    "temperature": round(float(day["temperature_2m"].mean()), 1),
                    "windspeed":   round(float(day["windspeed_10m"].mean()), 1),
                    "pressure":    round(float(day["surface_pressure"].mean()), 0),
                    "humidity":    round(float(day["relativehumidity_2m"].mean()), 0),
                    "pm25":        None,
                    "cached":      False,
                }
        except Exception as e:
            logger.warning("time_machine: błąd ERA5 offset=%d: %s", offset, e)

        return None

    today_w, past1_w, past2_w = await asyncio.gather(
        _day_data(0),
        _day_data(year_offset),
        _day_data(10),
    )

    def _make_entry(label: str, w: dict | None) -> dict:
        if w is None:
            return {"label": label, "error": True, "pm25": None, "classification": None}
        pm25 = w.get("pm25")
        return {"label": label, **w, "classification": classify_pm25(pm25)}

    return {
        "model": "db_cache",
        "comparison": [
            _make_entry("Ostatnia doba",           today_w),
            _make_entry(f"{year_offset} lat temu", past1_w),
            _make_entry("10 lat temu",             past2_w),
        ],
    }


# ── Tygodniowe porównanie PM — ostatni tydzień vs X lat temu ─────────────────

async def get_weekly_comparison_controller(lat: float, lon: float, year_offset: int) -> dict:
    """
    Zwraca godzinowe serie PM2.5 i PM10 dla:
      - ostatniego tygodnia  → SQLite (GIOŚ/Airly) lub CAMS reanalysis
      - tego samego tygodnia X lat temu → SQLite lub CAMS reanalysis

    Bez żadnego ML — wyłącznie zmierzone / reanalyzowane dane.
    """
    import asyncio
    import math
    from src.services.openmeteo import fetch_openmeteo_aq_recent, fetch_openmeteo_aq_history
    from src.models.database import get_cached_api_response, save_cached_api_response

    now = datetime.now()
    hist_ref   = now - timedelta(days=round(365.25 * year_offset))
    hist_start = hist_ref - timedelta(days=7)

    def _safe_float(v) -> float | None:
        try:
            f = float(v)
            return None if math.isnan(f) else round(f, 1)
        except Exception:
            return None

    def _df_to_series(df, base_dt: datetime, max_hours: int = 168) -> list[dict]:
        out = []
        for _, row in df.iterrows():
            try:
                ts = row["time"].to_pydatetime().replace(tzinfo=None)
            except Exception:
                continue
            offset_h = round((ts - base_dt).total_seconds() / 3600)
            if 0 <= offset_h < max_hours:
                out.append({
                    "hour_offset": offset_h,
                    "timestamp":   str(row["time"]),
                    "pm25": _safe_float(row.get("pm2_5")),
                    "pm10": _safe_float(row.get("pm10")),
                })
        return sorted(out, key=lambda x: x["hour_offset"])

    # ── Bieżący tydzień: CAMS NRT (past_days) — lag ~2h, zawsze dostępne ──────
    # past_days=8 → 192 godziny; bierzemy tylko pierwsze 168 (7 dni)
    curr_cache_key = f"weekly_nrt_{now.strftime('%Y-%m-%d')}"
    curr_base      = now - timedelta(days=7)
    curr_base_midnight = datetime(curr_base.year, curr_base.month, curr_base.day)

    async def _fetch_current() -> tuple[list[dict], str]:
        cached = get_cached_api_response(curr_cache_key, 3600)
        if cached is not None:
            return cached, "cams_nrt_cache"
        try:
            df = await fetch_openmeteo_aq_recent(lat, lon, past_days=8)
            result = _df_to_series(df, curr_base_midnight) if not df.empty else []
        except Exception as e:
            logger.warning("weekly_comparison NRT fetch failed: %s", e)
            result = []
        if result:
            save_cached_api_response(curr_cache_key, result)
        return result, "cams_nrt"

    # ── Historyczny tydzień: CAMS reanalysis (start/end date) — dane archiwalne ─
    hist_cache_key     = f"weekly_arch_{hist_start.strftime('%Y-%m-%d')}"
    hist_base_midnight = datetime(hist_start.year, hist_start.month, hist_start.day)

    async def _fetch_historical() -> tuple[list[dict], str]:
        cached = get_cached_api_response(hist_cache_key, 86400)
        if cached is not None:
            return cached, "cams_arch_cache"
        try:
            df = await fetch_openmeteo_aq_history(
                lat, lon,
                start_date=hist_start.strftime("%Y-%m-%d"),
                end_date=hist_ref.strftime("%Y-%m-%d"),
            )
            result = _df_to_series(df, hist_base_midnight) if not df.empty else []
        except Exception as e:
            logger.warning("weekly_comparison archive fetch failed: %s", e)
            result = []
        if result:
            save_cached_api_response(hist_cache_key, result)
        return result, "cams_archive"

    (current_series, current_source), (historical_series, historical_source) = await asyncio.gather(
        _fetch_current(),
        _fetch_historical(),
    )

    return {
        "current_week":      current_series,
        "historical_week":   historical_series,
        "historical_year":   hist_ref.year,
        "current_start":     curr_base_midnight.date().isoformat(),
        "historical_start":  hist_start.date().isoformat(),
        "current_source":    current_source,
        "historical_source": historical_source,
    }
