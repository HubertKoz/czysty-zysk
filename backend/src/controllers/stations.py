"""
Kontroler biznesowy dla stacji pomiarowych (GIOŚ i Airly).
Odpowiada za walidację wejścia, wywoływanie odpowiednich serwisów z warstwy src/services/
oraz ujednolicanie/agregację wyników z bazodanowym cacheowaniem.
"""

import asyncio
from fastapi import HTTPException
from src.services.airly import get_airly_measurements_near_point
from src.services.gios import get_gios_measurements_near_point
from src.services.cache_service import get_cached_data, save_cached_data
from src.config import settings


async def get_airly_stations_controller(
    lat: float,
    lon: float,
    max_results: int = 10,
    max_distance_km: float = 5.0,
):
    """Obsługuje pobieranie danych z sieci czujników lokalnych Airly z cacheowaniem bazodanowym."""
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
        raise HTTPException(status_code=400, detail="Niepoprawne współrzędne geograficzne GPS")
        
    # Spróbuj pobrać z cache — pomiń pusty cache gdy klucz jest teraz ustawiony
    cached = get_cached_data("airly", lat, lon, max_results, max_distance_km)
    if cached is not None and (cached or not settings.airly_api_key):
        return cached

    try:
        results = await get_airly_measurements_near_point(
            lat=lat,
            lon=lon,
            max_results=max_results,
            max_distance_km=max_distance_km,
        )
        if results:  # nie cachuj pustej listy
            save_cached_data("airly", lat, lon, max_results, max_distance_km, results)
        return results
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Błąd pobierania danych Airly: {str(e)}")


async def get_gios_stations_controller(
    lat: float,
    lon: float,
    max_results: int = 5,
    max_distance_km: float = 30.0,
):
    """Obsługuje pobieranie danych z oficjalnych stacji referencyjnych GIOŚ z cacheowaniem."""
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
        raise HTTPException(status_code=400, detail="Niepoprawne współrzędne geograficzne GPS")
        
    cached = get_cached_data("gios", lat, lon, max_results, max_distance_km)
    if cached is not None:
        return cached

    try:
        results = await get_gios_measurements_near_point(
            lat=lat,
            lon=lon,
            max_results=max_results,
            max_distance_km=max_distance_km,
        )
        save_cached_data("gios", lat, lon, max_results, max_distance_km, results)
        return results
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Błąd pobierania danych GIOŚ: {str(e)}")


async def get_merged_stations_controller(
    lat: float,
    lon: float,
    max_distance_km: float = 15.0,
):
    """
    Agreguje i łączy odczyty pomiarowe z obu sieci (państwowego GIOŚ oraz komercyjnego Airly)
    wokół zadanego punktu GPS w jedną, spójną listę z uwzględnieniem cache SQLite.
    """
    if not (-90.0 <= lat <= 90.0) or not (-180.0 <= lon <= 180.0):
        raise HTTPException(status_code=400, detail="Niepoprawne współrzędne geograficzne GPS")

    airly_results = get_cached_data("airly", lat, lon, max_results=15, max_distance_km=max_distance_km)
    gios_results  = get_cached_data("gios",  lat, lon, max_results=5,  max_distance_km=max_distance_km)

    # Traktuj pusty cache jako miss gdy klucz Airly jest teraz ustawiony
    if not airly_results and settings.airly_api_key:
        airly_results = None

    airly_task = None
    gios_task  = None

    if airly_results is None:
        airly_task = get_airly_measurements_near_point(
            lat=lat, lon=lon, max_results=15, max_distance_km=max_distance_km
        )
    if gios_results is None:
        gios_task = get_gios_measurements_near_point(
            lat=lat, lon=lon, max_results=5, max_distance_km=max_distance_km
        )

    # Pobieranie asynchroniczne i równoległe brakujących danych
    if airly_task or gios_task:
        tasks = []
        if airly_task:
            tasks.append(airly_task)
        if gios_task:
            tasks.append(gios_task)
            
        fetched_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        idx = 0
        if airly_task:
            res = fetched_results[idx]
            if isinstance(res, list):
                airly_results = res
                if res:  # nie cachuj pustej listy — klucz może być dopiero dodawany
                    save_cached_data("airly", lat, lon, 15, max_distance_km, airly_results)
            idx += 1
        if gios_task:
            res = fetched_results[idx]
            if isinstance(res, list):
                gios_results = res
                if res:
                    save_cached_data("gios", lat, lon, 5, max_distance_km, gios_results)
            idx += 1

    merged_results = []
    
    # Dołącz stacje referencyjne GIOŚ
    if isinstance(gios_results, list):
        merged_results.extend(gios_results)
        
    # Dołącz czujniki lokalne Airly
    if isinstance(airly_results, list):
        merged_results.extend(airly_results)
        
    return merged_results
