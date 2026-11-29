"""
Service do pobierania i strukturyzowania danych pomiarowych z czujników Airly.
Cache w api_cache (TTL 10 min) — klucz zawiera prefiks API key, więc zmiana klucza
automatycznie unieważnia stare wpisy.
"""

import asyncio
from typing import Any, Optional
import httpx
from src.config import settings
from src.models.database import get_cached_api_response, save_cached_api_response

BASE_URL = "https://airapi.airly.eu/v2"
_CACHE_TTL = 600  # 10 minut


async def get_airly_measurements_near_point(
    lat: float,
    lon: float,
    max_results: int = 10,
    max_distance_km: float = 5.0,
) -> list[dict[str, Any]]:
    """
    Wyszukuje najbliższe czujniki Airly w promieniu max_distance_km od zadanego punktu GPS.
    Wyniki cachowane w api_cache przez 10 minut. Zmiana klucza API unieważnia cache.
    """
    if not settings.airly_api_key:
        return []

    # Cache key zawiera pierwsze 8 znaków klucza — zmiana klucza = nowy cache
    key_prefix = settings.airly_api_key[:8]
    cache_key = f"airly_{round(lat, 2)}_{round(lon, 2)}_{max_results}_{max_distance_km}_{key_prefix}"
    cached = get_cached_api_response(cache_key, _CACHE_TTL)
    if cached is not None:
        return cached

    headers = {
        "apikey": settings.airly_api_key,
        "Accept-Language": "pl"
    }

    try:
        async with httpx.AsyncClient(timeout=10, headers=headers) as client:
            # Krok 1: Wyszukiwanie najbliższych instalacji czujników
            installations_resp = await client.get(
                f"{BASE_URL}/installations/nearest",
                params={
                    "lat": lat,
                    "lng": lon,
                    "maxDistanceKM": max_distance_km,
                    "maxResults": max_results,
                },
            )
            if installations_resp.status_code != 200:
                return []
            
            installations = installations_resp.json()
            if not installations:
                return []

            # Krok 2: Współbieżne pobieranie pomiarów dla każdego ze znalezionych czujników
            tasks = [
                client.get(
                    f"{BASE_URL}/measurements/installation",
                    params={"installationId": inst["id"]},
                )
                for inst in installations
            ]
            responses = await asyncio.gather(*tasks, return_exceptions=True)
            
    except Exception:
        return []

    results = []
    for inst, resp in zip(installations, responses):
        if isinstance(resp, Exception) or resp.status_code != 200:
            continue
        
        try:
            meas = resp.json()
            current = meas.get("current", {})
            values = {v["name"]: v["value"] for v in current.get("values", [])}
            indexes = current.get("indexes", [])
            
            # Ekstrakcja indeksu AIRLY_CAQI (indeks jakości powietrza Airly)
            caqi_val = None
            caqi_desc = None
            caqi_color = None
            for idx in indexes:
                if idx.get("name") == "AIRLY_CAQI":
                    caqi_val = idx.get("value")
                    caqi_desc = idx.get("description")
                    caqi_color = idx.get("color")
                    break

            # Budowa ujednoliconego słownika wyjściowego
            results.append({
                "id": f"airly_{inst['id']}",
                "name": inst.get("address", {}).get("displayAddress1") or f"Czujnik Airly #{inst['id']}",
                "lat": inst["location"]["latitude"],
                "lon": inst["location"]["longitude"],
                "address": inst.get("address", {}).get("displayAddress2") or "",
                "pm1": values.get("PM1"),
                "pm25": values.get("PM2.5") or values.get("PM25"),
                "pm10": values.get("PM10"),
                "caqi": caqi_val,
                "caqi_description": caqi_desc,
                "caqi_color": caqi_color,
                "timestamp": current.get("tillDateTime"),
                "meteo": {
                    "temperature": values.get("TEMPERATURE"),
                    "humidity": values.get("HUMIDITY"),
                    "pressure": values.get("PRESSURE"),
                },
                "source": "airly"
            })
        except (TypeError, KeyError, ValueError):
            continue

    if results:
        save_cached_api_response(cache_key, results)
    return results
