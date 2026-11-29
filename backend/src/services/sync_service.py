"""
Serwis automatycznej synchronizacji danych pomiarowych i meteorologicznych do SQLite.
Pobiera i zapisuje odczyty bieżące, z ostatniego tygodnia oraz z lat ubiegłych.
"""

import logging
import asyncio
from datetime import datetime, timedelta
import pandas as pd
from typing import List

from src.config import settings
from src.models.database import upsert_historical_measurement, get_historical_measurements_range
from src.services import openmeteo
from src.services import gios

logger = logging.getLogger(__name__)

# Współrzędne Nowego Sącza
LAT = settings.ns_lat
LON = settings.ns_lon

async def sync_current_hour() -> dict:
    """
    Pobiera dane pomiarowe (GIOŚ/Airly) oraz pogodę z bieżącej godziny i upsertuje do SQLite.
    """
    logger.info("Rozpoczęcie synchronizacji dla bieżącej godziny...")
    now = datetime.now()
    timestamp_str = now.strftime("%Y-%m-%d %H:00:00")
    
    # 1. Pobieramy pogodę (Open-Meteo current)
    temp = None
    wind = None
    hum = None
    press = None
    try:
        weather_data = await openmeteo.fetch_openmeteo_current_weather(LAT, LON)
        if weather_data:
            temp = weather_data.get("temperature")
            wind = weather_data.get("windspeed")
            hum = weather_data.get("humidity")
            press = weather_data.get("pressure")
    except Exception as e:
        logger.warning("Nie udało się pobrać bieżącej pogody: %s", e)

    # 2. Pobieramy PM2.5 i PM10 (GIOŚ / fallback)
    pm25 = None
    pm10 = None
    try:
        # Pobieramy historię ostatnich 24h z GIOŚ i bierzemy ostatni niepusty odczyt
        df_gios = await gios.fetch_gios_pm25_history(days=1)
        if not df_gios.empty:
            pm25 = float(df_gios.tail(1)["pm25"].values[0])
            
        # Spróbujmy pobrać PM10 ze stacji
        sensors = await gios.fetch_gios_sensors()
        pm10_sensors = [s for s in sensors if s.get("Wskaźnik - kod") == "PM10"]
        for s in pm10_sensors:
            sid = s.get("Identyfikator stanowiska")
            df_pm10 = await gios.fetch_gios_data(sid)
            if not df_pm10.empty:
                pm10 = float(df_pm10.tail(1)["value"].values[0])
                break
    except Exception as e:
        logger.warning("Nie udało się pobrać bieżących zanieczyszczeń GIOŚ: %s", e)

    # Budujemy paczkę danych
    record = {
        "timestamp": timestamp_str,
        "pm25": pm25,
        "pm10": pm10,
        "temperature": temp,
        "windspeed": wind,
        "humidity": hum,
        "pressure": press,
        "source": "current_sync"
    }
    
    upsert_historical_measurement(record)
    logger.info("Zsynchronizowano bieżącą godzinę: %s", record)
    return record

async def sync_past_week() -> int:
    """
    Pobiera i uzupełnia całą historię pomiarów z ostatnich 7 dni (168 godzin) z GIOŚ i Open-Meteo.
    Zwraca liczbę zaktualizowanych godzin.
    """
    logger.info("Rozpoczęcie synchronizacji z ostatniego tygodnia...")
    
    # 1. Pobierz pogodę historyczną (ERA5) z ostatnich 7 dni
    try:
        df_weather = await openmeteo.fetch_openmeteo_history(LAT, LON, days=7)
    except Exception as e:
        logger.error("Nie udało się pobrać pogody historycznej dla tygodnia: %s", e)
        return 0

    # 2. Pobierz zanieczyszczenia z GIOŚ z ostatnich 7 dni
    pm25_map = {}
    pm10_map = {}
    try:
        df_pm25 = await gios.fetch_gios_pm25_history(days=7)
        if not df_pm25.empty:
            for _, row in df_pm25.iterrows():
                ts = row["date"].strftime("%Y-%m-%d %H:00:00")
                pm25_map[ts] = float(row["pm25"])

        sensors = await gios.fetch_gios_sensors()
        pm10_sensors = [s for s in sensors if s.get("Wskaźnik - kod") == "PM10"]
        for s in pm10_sensors:
            sid = s.get("Identyfikator stanowiska")
            df_pm10 = await gios.fetch_gios_data(sid)
            if not df_pm10.empty:
                for _, row in df_pm10.iterrows():
                    ts = row["date"].strftime("%Y-%m-%d %H:00:00")
                    pm10_map[ts] = float(row["value"])
                break
    except Exception as e:
        logger.warning("Nie udało się pobrać zanieczyszczeń z tygodnia: %s", e)

    # 3. Zintegruj i zapisz dane godzina po godzinie
    count = 0
    if not df_weather.empty:
        for _, row in df_weather.iterrows():
            ts_str = row["time"].strftime("%Y-%m-%d %H:00:00")
            
            record = {
                "timestamp": ts_str,
                "pm25": pm25_map.get(ts_str),
                "pm10": pm10_map.get(ts_str),
                "temperature": float(row["temperature_2m"]) if "temperature_2m" in row else None,
                "windspeed": float(row["windspeed_10m"]) if "windspeed_10m" in row else None,
                "humidity": float(row["relativehumidity_2m"]) if "relativehumidity_2m" in row else None,
                "pressure": float(row["surface_pressure"]) if "surface_pressure" in row else None,
                "source": "past_week_sync"
            }
            upsert_historical_measurement(record)
            count += 1

    logger.info("Ukończono synchronizację tygodniową. Zaktualizowano wierszy: %d", count)
    return count

async def sync_historical_years(years: List[int] = [1, 2, 3, 5, 10, 15, 20]) -> int:
    """
    Synchronizuje dane pogodowe (ERA5) dla odpowiednich tygodni w ubiegłych latach.
    PM2.5/PM10 = None dla danych historycznych — nie przewidujemy, zostawiamy puste.
    Zwraca całkowitą liczbę zaktualizowanych godzin.
    """
    logger.info("Rozpoczęcie synchronizacji lat historycznych: %s", years)
    total_count = 0
    now = datetime.now()

    for offset in years:
        logger.info("Pobieranie tygodnia klimatycznego dla roku: -%d lat...", offset)
        target_date = now - timedelta(days=round(365.25 * offset))
        start_str = (target_date - timedelta(days=3)).strftime("%Y-%m-%d")
        end_str   = (target_date + timedelta(days=3)).strftime("%Y-%m-%d")

        try:
            df = await openmeteo.fetch_openmeteo_history(LAT, LON, start_date=start_str, end_date=end_str)
            if df.empty:
                continue

            for _, row in df.iterrows():
                record = {
                    "timestamp":   row["time"].strftime("%Y-%m-%d %H:00:00"),
                    "pm25":        None,
                    "pm10":        None,
                    "temperature": float(row["temperature_2m"])      if "temperature_2m"      in row else None,
                    "windspeed":   float(row["windspeed_10m"])        if "windspeed_10m"        in row else None,
                    "humidity":    float(row["relativehumidity_2m"])  if "relativehumidity_2m"  in row else None,
                    "pressure":    float(row["surface_pressure"])     if "surface_pressure"     in row else None,
                    "source":      "historical_sync",
                }
                upsert_historical_measurement(record)
                total_count += 1
        except Exception as e:
            logger.warning("Błąd pobierania tygodnia historycznego dla offsetu %d: %s", offset, e)

    logger.info("Ukończono synchronizację historyczną. Zaktualizowano łącznie wierszy: %d", total_count)
    return total_count

async def sync_cams_forecast() -> None:
    """
    Bezpośrednio pobiera prognozę CAMS i nadpisuje SQLite api_cache.
    Wywołanie co godzinę przez run_full_sync — cache zawsze świeży.
    """
    from src.models.database import save_cached_api_response
    from src.controllers.weather import classify_pm25

    HORIZON = 12
    cache_key = f"cams_forecast_{round(LAT, 3)}_{round(LON, 3)}_{HORIZON}"

    try:
        df = await openmeteo.fetch_openmeteo_aq_forecast(LAT, LON, days=1)
        if df.empty:
            logger.warning("sync_cams_forecast: pusty DataFrame z Open-Meteo")
            return
        forecast = []
        for _, row in df.head(HORIZON).iterrows():
            pm25 = float(row.get("pm2_5") or 0)
            forecast.append({
                "time": row["time"].isoformat(),
                "pm25": round(pm25, 1),
                "pm10": round(float(row.get("pm10") or 0), 1),
                **classify_pm25(pm25),
            })
        save_cached_api_response(cache_key, forecast)
        logger.info("Prognoza CAMS 12h zaktualizowana w cache, %d punktów.", len(forecast))
    except Exception as e:
        logger.warning("Błąd synchronizacji prognozy CAMS: %s", e)


async def run_full_sync() -> None:
    """
    Uruchamia pełną sekwencję synchronizacji danych.
    """
    logger.info(">>> ROZPOCZĘCIE PEŁNEJ PROCEDURY SYNCHRONIZACJI DANYCH <<<")
    try:
        await sync_current_hour()
    except Exception as e:
        logger.error("Błąd w sync_current_hour: %s", e)

    try:
        await sync_past_week()
    except Exception as e:
        logger.error("Błąd w sync_past_week: %s", e)

    try:
        await sync_cams_forecast()
    except Exception as e:
        logger.error("Błąd w sync_cams_forecast: %s", e)

    try:
        await sync_historical_years()
    except Exception as e:
        logger.error("Błąd w sync_historical_years: %s", e)
    logger.info(">>> PEŁNA PROCEDURA SYNCHRONIZACJI ZAKOŃCZONA SUKCESEM <<<")
