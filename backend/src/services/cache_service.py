"""
Service cache'owania zapytań do zewnętrznych i limitowanych API (Airly, GIOŚ) w bazie danych SQLite.
Obsługuje porównanie parametrów pod kątem minimalnych różnic (np. zmiana współrzędnych GPS mniejsza niż zdefiniowany próg).
"""

import json
from datetime import datetime
from typing import Any, Optional
from src.models.database import get_db_connection
from src.config import settings

def get_cached_data(
    service_name: str,
    lat: float,
    lon: float,
    max_results: int,
    max_distance_km: float,
    max_age_seconds: Optional[int] = None,
    distance_threshold: float = 0.005  # Ok. 500 metrów
) -> Optional[Any]:
    """
    Pobiera dane z cache, jeśli parametry nie zmieniły się lub zmieniły się bardzo mało.
    Dla czasu sprawdzany jest max_age_seconds (domyślnie settings.cache_ttl_seconds).
    """
    if max_age_seconds is None:
        max_age_seconds = settings.cache_ttl_seconds

    conn = get_db_connection()
    try:
        prefix = f"{service_name}::"
        cursor = conn.execute(
            "SELECT cache_key, response_json, updated_at FROM api_cache WHERE cache_key LIKE ?",
            (prefix + "%",)
        )
        rows = cursor.fetchall()
        
        for row in rows:
            key = row["cache_key"]
            # Format klucza: {service_name}::{lat}::{lon}::{max_results}::{max_distance_km}
            parts = key.split("::")
            if len(parts) != 5:
                continue
            
            try:
                cached_lat = float(parts[1])
                cached_lon = float(parts[2])
                cached_max_results = int(parts[3])
                cached_max_distance_km = float(parts[4])
            except ValueError:
                continue
                
            # Sprawdzamy czy parametry strukturalne zapytania są takie same
            if cached_max_results != max_results or abs(cached_max_distance_km - max_distance_km) > 1e-5:
                continue
                
            # Sprawdzamy czy zmiana lokalizacji jest minimalna (poniżej progu)
            # Narazie zgodnie z założeniem użytkownika lokalizacja zazwyczaj się nie zmienia,
            # ale jeśli się zmieni o minimalny ułamek stopnia, to również serwujemy cache.
            lat_diff = abs(cached_lat - lat)
            lon_diff = abs(cached_lon - lon)
            if lat_diff > distance_threshold or lon_diff > distance_threshold:
                continue
                
            # Sprawdzamy czas (wiek cache)
            updated_at_str = row["updated_at"]
            try:
                updated_at = datetime.strptime(updated_at_str, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                try:
                    updated_at = datetime.fromisoformat(updated_at_str)
                except Exception:
                    continue
                    
            age_seconds = (datetime.now() - updated_at).total_seconds()
            if age_seconds <= max_age_seconds:
                return json.loads(row["response_json"])
                
        return None
    except Exception:
        return None
    finally:
        conn.close()

def save_cached_data(
    service_name: str,
    lat: float,
    lon: float,
    max_results: int,
    max_distance_km: float,
    data: Any
) -> None:
    """
    Zapisuje dane do cache SQLite pod kluczem uwzględniającym parametry.
    """
    cache_key = f"{service_name}::{lat:.6f}::{lon:.6f}::{max_results}::{max_distance_km:.1f}"
    conn = get_db_connection()
    try:
        response_json = json.dumps(data)
        updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.execute("""
            INSERT INTO api_cache (cache_key, response_json, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                response_json = excluded.response_json,
                updated_at = excluded.updated_at;
        """, (cache_key, response_json, updated_at))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()
