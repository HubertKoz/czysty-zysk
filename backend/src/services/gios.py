"""
Service do pobierania i strukturyzowania danych pomiarowych ze stacji GIOŚ.
Zaimplementowany na bazie nowej specyfikacji OpenAPI (Swagger) GIOŚ v1/rest (dane z 2025/2026).
"""

import asyncio
import math
from datetime import datetime, timedelta
from typing import Any, Optional

import httpx
import pandas as pd

from src.config import settings

BASE_URL = "https://api.gios.gov.pl/pjp-api/v1/rest"

_STATIONS_CACHE_KEY = "gios_all_stations"
_STATIONS_CACHE_TTL = 86400  # 24h — lista stacji zmienia się rzadko

# Measurements in-memory cache (TTL 5 min) — na warstwie nad DB
_measurements_cache: dict = {}
_MEASUREMENTS_TTL_SECS = 300



def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Oblicza odległość między dwoma punktami GPS w kilometrach."""
    r = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lon / 2) ** 2
    )
    return r * 2 * math.asin(math.sqrt(a))


def map_gios_index_color(level_id: int) -> str:
    """Mapuje identyfikator poziomu indeksu GIOŚ na spójne kolory HEX."""
    # Poziomy indeksu GIOŚ: 0 - Bardzo dobry, 1 - Dobry, itd.
    mapping = {
        0: "#00e400",  # Bardzo dobry
        1: "#ddcc00",  # Dobry
        2: "#ff7e00",  # Umiarkowany
        3: "#ff3a00",  # Dostateczny
        4: "#ff0000",  # Zły
        5: "#8f3f97",  # Bardzo zły
    }
    return mapping.get(level_id, "#555555")


def datetime_from_gios(date_str: str) -> datetime:
    """Konwertuje czas tekstowy GIOŚ ("YYYY-MM-DD HH:MM:SS") na obiekt datetime."""
    return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")


async def fetch_gios_sensors(station_id: int = settings.gios_station_id) -> list[dict]:
    """Zwraca listę czujników dla stacji GIOŚ."""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(f"{BASE_URL}/station/sensors/{station_id}")
        r.raise_for_status()
        return r.json().get("Lista stanowisk pomiarowych dla podanej stacji", [])


async def fetch_gios_data(sensor_id: int) -> pd.DataFrame:
    """Pobiera dane pomiarowe dla czujnika GIOŚ. Zwraca DataFrame z kolumnami ['date', 'value']."""
    async with httpx.AsyncClient(timeout=15) as client:
        r = await client.get(f"{BASE_URL}/data/getData/{sensor_id}")
        r.raise_for_status()
        data = r.json()

    rows = data.get("Lista danych pomiarowych", [])
    if not rows:
        return pd.DataFrame(columns=["date", "value"])

    mapped = [
        {"date": e.get("Data"), "value": e.get("Wartość")}
        for e in rows
        if e.get("Wartość") is not None and e.get("Data") is not None
    ]
    if not mapped:
        return pd.DataFrame(columns=["date", "value"])

    df = pd.DataFrame(mapped)
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.dropna(subset=["value"]).sort_values("date").reset_index(drop=True)


async def fetch_gios_index(station_id: int = settings.gios_station_id) -> dict:
    """Aktualny indeks jakości powietrza ze stacji GIOŚ."""
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.get(f"{BASE_URL}/aqindex/getIndex/{station_id}")
        r.raise_for_status()
        return r.json()


async def fetch_gios_pm25_history(days: int = 30) -> pd.DataFrame:
    """
    Pobiera historię PM2.5 dla stacji NS z cacheowaniem SQLite (TTL 30 min).
    Zwraca DataFrame z kolumnami ['date', 'pm25'].
    """
    from src.models.database import get_cached_api_response, save_cached_api_response

    cache_key = f"gios_pm25_history_{days}"
    cached = get_cached_api_response(cache_key, 1800)
    if cached is not None:
        try:
            df = pd.DataFrame(cached)
            df["date"] = pd.to_datetime(df["date"])
            return df
        except Exception:
            pass

    try:
        sensors = await fetch_gios_sensors()
        pm25_sensors = [
            s for s in sensors
            if s.get("Wskaźnik - kod") == "PM2.5"
            and s.get("Identyfikator stanowiska") is not None
        ]
        for s in pm25_sensors:
            sid = s["Identyfikator stanowiska"]
            try:
                df = await fetch_gios_data(sid)
                if not df.empty:
                    df = df.rename(columns={"value": "pm25"})
                    records = df.assign(
                        date=df["date"].dt.strftime("%Y-%m-%dT%H:%M:%S")
                    ).to_dict(orient="records")
                    save_cached_api_response(cache_key, records)
                    return df
            except Exception:
                continue
    except Exception:
        pass

    return pd.DataFrame(columns=["date", "pm25"])


async def get_gios_measurements_near_point(
    lat: float,
    lon: float,
    max_results: int = 5,
    max_distance_km: float = 30.0,
) -> list[dict[str, Any]]:
    """
    Wyszukuje stacje referencyjne GIOŚ w promieniu max_distance_km od zadanego punktu GPS,
    a następnie współbieżnie pobiera dla nich aktualne odczyty zanieczyszczeń oraz indeks jakości.
    Priorytet cache: in-memory (5 min) → api_cache DB (24h) → GIOŚ API.
    """
    from src.models.database import get_cached_api_response, save_cached_api_response

    # In-memory cache dla wyników pomiarów (5 min)
    meas_key = (round(lat, 2), round(lon, 2), max_results, max_distance_km)
    cached = _measurements_cache.get(meas_key)
    if cached and (datetime.utcnow() - cached["ts"]).total_seconds() < _MEASUREMENTS_TTL_SECS:
        return cached["data"]

    # DB cache dla listy stacji (24h) — unikamy wolnego fetcha 500 stacji przy każdym restarcie
    all_stations = get_cached_api_response(_STATIONS_CACHE_KEY, _STATIONS_CACHE_TTL) or []

    async with httpx.AsyncClient(timeout=10) as client:
        # Pobierz listę stacji z API jeśli brak w cache
        if not all_stations:
            try:
                stations_resp = await client.get(f"{BASE_URL}/station/findAll?size=500", timeout=8)
                if stations_resp.status_code == 200:
                    all_stations = stations_resp.json().get("Lista stacji pomiarowych", [])
                    if all_stations:
                        save_cached_api_response(_STATIONS_CACHE_KEY, all_stations)
            except Exception:
                pass

        # Krok 2: Filtruj stacje według odległości
        nearby_stations = []
        for s in all_stations:
            try:
                # W nowym API współrzędne są w kluczach "WGS84 φ N" oraz "WGS84 λ E"
                s_lat = float(s["WGS84 φ N"])
                s_lon = float(s["WGS84 λ E"])
                dist = haversine(lat, lon, s_lat, s_lon)
                if dist <= max_distance_km:
                    nearby_stations.append((dist, s))
            except (TypeError, ValueError, KeyError):
                continue

        # Sortuj po odległości i wybierz najbliższe
        nearby_stations.sort(key=lambda x: x[0])
        selected_stations = [s for _, s in nearby_stations[:max_results]]

        if not selected_stations:
            return []

        # Krok 3: Pobierz dane dla każdej wyselekcjonowanej stacji
        results = []
        
        async def _fetch_station_details(station: dict) -> Optional[dict]:
            sid = station.get("Identyfikator stacji")
            if sid is None:
                return None
                
            name = station.get("Nazwa stacji") or f"Stacja referencyjna #{sid}"
            lat_s = float(station["WGS84 φ N"])
            lon_s = float(station["WGS84 λ E"])
            address = station.get("Ulica") or ""
            
            try:
                # 3a. Pobierz czujniki przypisane do stacji
                sensors_resp = await client.get(f"{BASE_URL}/station/sensors/{sid}", timeout=6)
                if sensors_resp.status_code != 200:
                    return None
                
                sensors_json = sensors_resp.json()
                sensors = sensors_json.get("Lista stanowisk pomiarowych dla podanej stacji", [])
                
                # 3b. Pobierz indeks jakości powietrza dla stacji
                index_resp = await client.get(f"{BASE_URL}/aqindex/getIndex/{sid}", timeout=6)
                index_data = index_resp.json() if index_resp.status_code == 200 else {}
                
                # Ekstrakcja indeksu ze słownika "AqIndex"
                st_index = index_data.get("AqIndex") or {}
                aqi_val = st_index.get("Wartość indeksu")
                aqi_desc = st_index.get("Nazwa kategorii indeksu")
                
                # Jeśli indeks ogólny jest nieokreślony (-1), bierzemy indeks PM2.5 lub PM10
                if aqi_val == -1 or aqi_val is None:
                    aqi_val = st_index.get("Wartość indeksu dla wskaźnika PM2.5")
                    aqi_desc = st_index.get("Nazwa kategorii indeksu dla wskaźnika PM2.5")
                    if aqi_val is None:
                        aqi_val = st_index.get("Wartość indeksu dla wskaźnika PM10")
                        aqi_desc = st_index.get("Nazwa kategorii indeksu dla wskaźnika PM10")
                
                aqi_color = map_gios_index_color(aqi_val) if aqi_val is not None else None

                # Optymalizacja: pobieramy odczyty wyłącznie dla PM2.5 i PM10 (kluczowe na mapie),
                # oszczędzając 70% ruchu sieciowego i eliminując limity GIOŚ API.
                target_codes = {"PM2.5", "PM10"}
                filtered_sensors = [
                    sensor for sensor in sensors
                    if sensor.get("Wskaźnik - kod") in target_codes
                    and sensor.get("Identyfikator stanowiska") is not None
                ]

                # 3c. Równolegle pobierz odczyty ze stacji
                sensor_tasks = [
                    client.get(f"{BASE_URL}/data/getData/{sensor['Identyfikator stanowiska']}", timeout=6)
                    for sensor in filtered_sensors
                ]
                sensor_responses = await asyncio.gather(*sensor_tasks, return_exceptions=True)
                
                pollutant_values = {}
                measurement_timestamp = None
                
                for sensor, resp in zip(filtered_sensors, sensor_responses):
                    if isinstance(resp, Exception) or resp.status_code != 200:
                        continue
                    
                    data_resp = resp.json()
                    values = data_resp.get("Lista danych pomiarowych", [])
                    
                    sensor_val = None
                    for entry in values:
                        if entry.get("Wartość") is not None:
                            sensor_val = round(float(entry["Wartość"]), 1)
                            if measurement_timestamp is None:
                                measurement_timestamp = entry.get("Data")
                            break
                            
                    code = sensor.get("Wskaźnik - kod")
                    if code and sensor_val is not None:
                        pollutant_values[code] = sensor_val
                
                if measurement_timestamp:
                    try:
                        dt = datetime_from_gios(measurement_timestamp)
                        iso_timestamp = dt.isoformat() + "+02:00"
                    except Exception:
                        iso_timestamp = measurement_timestamp
                else:
                    iso_timestamp = None

                return {
                    "id": f"gios_{sid}",
                    "name": name,
                    "lat": lat_s,
                    "lon": lon_s,
                    "address": address,
                    "pm1": None,
                    "pm25": pollutant_values.get("PM2.5"),
                    "pm10": pollutant_values.get("PM10"),
                    "o3": None,
                    "no2": None,
                    "so2": None,
                    "co": None,
                    "c6h6": None,
                    "caqi": aqi_val if aqi_val != -1 else None,
                    "caqi_description": aqi_desc,
                    "caqi_color": aqi_color,
                    "timestamp": iso_timestamp,
                    "meteo": {
                        "temperature": None,
                        "humidity": None,
                        "pressure": None,
                    },
                    "source": "gios"
                }
            except Exception:
                return None

        # Wykonaj zapytania dla wszystkich stacji równolegle
        station_tasks = [_fetch_station_details(st) for st in selected_stations]
        station_results = await asyncio.gather(*station_tasks, return_exceptions=True)
        
        for r in station_results:
            if isinstance(r, dict) and r is not None:
                results.append(r)

    _measurements_cache[meas_key] = {"ts": datetime.utcnow(), "data": results}
    return results
