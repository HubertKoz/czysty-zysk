"""
Enhancement Mode — Wind-Adjusted Spatial Interpolation

Implementuje podejście opisane w:
  "Machine Learning for Urban Air Quality Analytics: A Survey" (Han et al., 2023)
  Section 4.1.1 — Spatial interpolation
  Section 3.2  — Pollution Propagation Patterns (wind transport)

Algorytm:
  1. Pobierz aktualne odczyty PM2.5/PM10 ze stacji GIOŚ w promieniu ~100 km
  2. Pobierz aktualny wiatr (prędkość + kierunek) z Open-Meteo dla centrum NS
  3. Dla każdego punktu siatki (lat, lon) oblicz wind-adjusted IDW:
     - klasyczna waga IDW: w_i = 1 / d_i^p
     - korekta wiatrowa: faktor anizotropii na podstawie kąta między
       kierunkiem wiatru a wektorem punkt→stacja
       (stacje pod wiatr mają wyższy wpływ — transport zanieczyszczeń)
  4. Opcjonalne: Land-use correction — wyższe wartości w obszarach
     z gęstą zabudową, niższe w terenach zielonych
  5. Zwróć siatkę wartości + metadane (stacje, parametry wiatru)

Referencja dla wind-adjusted IDW:
  Zheng et al. (2013) — U-Air: inferring fine-grained air quality via
  heterogeneous urban data (meteorology + POI + road network)

  Liang et al. (2018) — strong winds create anisotropic spatial correlation;
  IDW extended with wind_factor = 1 + α·cos(angle_to_source - wind_direction)
"""

import asyncio
import math
from dataclasses import dataclass
from typing import Optional

import httpx
import numpy as np

# ─── Stałe ────────────────────────────────────────────────────────────────────

# Bounding box Nowego Sącza i okolic (~15 km w każdą stronę)
NS_BBOX = {
    "lat_min": 49.50,
    "lat_max": 49.75,
    "lon_min": 20.55,
    "lon_max": 20.90,
}

NS_CENTER = (49.6247, 20.7122)

# API
# API
GIOS_BASE = "https://api.gios.gov.pl/pjp-api/v1/rest"

# IDW power parameter (p=2 standardowo; p=1.5 lepsza dla zanieczyszczeń)
IDW_POWER = 1.5

# Waga korekty wiatrowej: α = 0 → brak korekty (klasyczne IDW)
# α = 0.8 → silna anizotropia (transport ważniejszy niż odległość)
WIND_ALPHA = 0.7

# Minimalna odległość (unikamy dzielenia przez zero), w stopniach
MIN_DIST_DEG = 0.001  # ~100 m

# Znane stacje GIOŚ w Małopolsce (fallback gdy API niedostępne)
# Format: (station_id, nazwa, lat, lon, sensor_id_pm25, sensor_id_pm10)
KNOWN_STATIONS = [
    (426,  "Nowy Sącz — Nadbrzeżna",       49.6247, 20.7122, 32437, 2941), # Zaktualizowane do sprawnych czujników auto
    (400,  "Kraków — Aleja Krasińskiego",   50.0570, 19.9270, 14267, 14266),
    (404,  "Kraków — Bujaka",               50.0103, 19.9497, 14290, 14289),
    (10139,"Tarnów — Bitwy pod Studzianami",50.0050, 20.9900, 17084, 17083),
    (10888,"Nowy Targ — Jana Pawła II",     49.4769, 20.0278, 18571, 18570),
    (552,  "Zakopane — Kamieniec",          49.2958, 19.9619, 16069, 16068),
    (414,  "Kraków — Złoty Róg",            50.0698, 20.0222, 14332, 14331),
]

# Land-use korekta (mnożnik) — uproszczona mapa NS
# W pełnej implementacji: dane z OSM / Corine Land Cover
LAND_USE_FACTORS = {
    # (lat_min, lat_max, lon_min, lon_max): factor
    # Centrum NS (gęsta zabudowa, ruch)
    (49.610, 49.640, 20.680, 20.730): 1.25,
    # Dzielnica Przetakówka / Chruślice (zabudowa jednorodzinna)
    (49.620, 49.650, 20.730, 20.780): 1.15,
    # Tereny zielone nad Dunajcem
    (49.600, 49.630, 20.680, 20.720): 0.85,
    # Góry na południe
    (49.500, 49.580, 20.550, 20.900): 0.70,
}


# ─── Struktury danych ──────────────────────────────────────────────────────────

@dataclass
class StationReading:
    station_id: int
    name: str
    lat: float
    lon: float
    pm25: Optional[float]
    pm10: Optional[float]
    source: str  # "gios_live" | "gios_cached" | "synthetic"


@dataclass
class WindData:
    speed_ms: float         # prędkość wiatru [m/s]
    direction_deg: float    # skąd wieje wiatr [stopnie, 0=N, 90=E, 180=S, 270=W]
    temperature_c: float
    humidity_pct: float
    source: str


@dataclass
class EnhancedGrid:
    lats: list[float]
    lons: list[float]
    pm25: list[list[Optional[float]]]   # [row][col]
    pm10: list[list[Optional[float]]]
    confidence: list[list[float]]       # 0–1, based on distance to nearest station
    wind: WindData
    stations: list[StationReading]
    grid_shape: tuple[int, int]
    bbox: dict
    algorithm: str


# ─── Pobieranie danych ────────────────────────────────────────────────────────

from src.services import openmeteo

# ─── In-process cache (w pamięci procesu) ────────────────────────────────────
import time as _time

_wind_cache:    dict = {}   # {key: {"data": WindData,           "ts": float}}
_station_cache: dict = {}   # {key: {"data": list[StationReading],"ts": float}}
_WIND_TTL    = 600   # 10 minut
_STATION_TTL = 600   # 10 minut


async def fetch_wind_data(lat: float = NS_CENTER[0], lon: float = NS_CENTER[1]) -> WindData:
    """Pobiera dane wiatrowe z Open-Meteo. Cache in-process 10 min."""
    key = (round(lat, 2), round(lon, 2))
    entry = _wind_cache.get(key)
    if entry and (_time.monotonic() - entry["ts"]) < _WIND_TTL:
        return entry["data"]

    try:
        data = await openmeteo.fetch_openmeteo_current_weather(lat, lon)
        wind = WindData(
            speed_ms=data["windspeed_ms"],
            direction_deg=data["winddirection_deg"],
            temperature_c=data["temperature_c"],
            humidity_pct=data["humidity_pct"],
            source="open_meteo_live",
        )
    except Exception:
        wind = WindData(speed_ms=None, direction_deg=None,
                        temperature_c=None, humidity_pct=None, source="no_data")

    _wind_cache[key] = {"data": wind, "ts": _time.monotonic()}
    return wind


async def _fetch_openmeteo_aq(lat: float, lon: float) -> tuple[Optional[float], Optional[float]]:
    """
    Pobiera PM2.5 i PM10 z Open-Meteo Air Quality API przy użyciu serwisu openmeteo.
    Używane jako fallback gdy GIOŚ nie odpowiada.
    """
    return await openmeteo.fetch_openmeteo_current_aq(lat, lon)


async def fetch_station_readings() -> list[StationReading]:
    """
    Pobiera odczyty PM2.5/PM10 ze stacji GIOŚ. Cache in-process 10 min.
    Fallback Open-Meteo CAMS gdy GIOŚ nie odpowiada.
    """
    _CACHE_KEY = "stations"
    entry = _station_cache.get(_CACHE_KEY)
    if entry and (_time.monotonic() - entry["ts"]) < _STATION_TTL:
        return entry["data"]

    async def _fetch_one(station_info: tuple) -> StationReading:
        sid, name, lat, lon, pm25_sensor, pm10_sensor = station_info
        pm25 = pm10 = None
        source = "gios_live"

        try:
            async with httpx.AsyncClient(timeout=8) as client:
                # PM2.5
                r25 = await client.get(f"{GIOS_BASE}/data/getData/{pm25_sensor}")
                if r25.status_code == 200:
                    vals = r25.json().get("Lista danych pomiarowych", [])
                    for entry in vals:
                        val = entry.get("Wartość")
                        if val is not None:
                            pm25 = round(float(val), 1)
                            break

                # PM10
                r10 = await client.get(f"{GIOS_BASE}/data/getData/{pm10_sensor}")
                if r10.status_code == 200:
                    vals = r10.json().get("Lista danych pomiarowych", [])
                    for entry in vals:
                        val = entry.get("Wartość")
                        if val is not None:
                            pm10 = round(float(val), 1)
                            break
        except Exception:
            source = "gios_unavailable"

        # Jeśli GIOŚ nie dał danych — próbuj Open-Meteo AQ (model CAMS)
        if pm25 is None and pm10 is None:
            aq_pm25, aq_pm10 = await _fetch_openmeteo_aq(lat, lon)
            if aq_pm25 is not None or aq_pm10 is not None:
                pm25 = aq_pm25
                pm10 = aq_pm10
                source = "openmeteo_cams"
            else:
                # Brak zmockowanych danych! Zwracamy brak danych
                pm25 = None
                pm10 = None
                source = "no_data"
        elif pm25 is None or pm10 is None:
            # Jeden pollutant brakuje — uzupełnij z Open-Meteo
            aq_pm25, aq_pm10 = await _fetch_openmeteo_aq(lat, lon)
            if pm25 is None and aq_pm25 is not None:
                pm25 = aq_pm25
                source = "gios+openmeteo"
            if pm10 is None and aq_pm10 is not None:
                pm10 = aq_pm10
                source = "gios+openmeteo"

        return StationReading(
            station_id=sid, name=name, lat=lat, lon=lon,
            pm25=pm25, pm10=pm10, source=source,
        )

    tasks = [_fetch_one(s) for s in KNOWN_STATIONS]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    stations = [r for r in results if isinstance(r, StationReading)]
    _station_cache[_CACHE_KEY] = {"data": stations, "ts": _time.monotonic()}
    return stations


# ─── Geometria ────────────────────────────────────────────────────────────────

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Odległość między dwoma punktami w kilometrach."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlon / 2) ** 2)
    return R * 2 * math.asin(math.sqrt(a))


def bearing(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Kąt azymutu od punktu 1 do punktu 2 w stopniach (0=N, 90=E).
    """
    dlon = math.radians(lon2 - lon1)
    lat1_r = math.radians(lat1)
    lat2_r = math.radians(lat2)
    x = math.sin(dlon) * math.cos(lat2_r)
    y = (math.cos(lat1_r) * math.sin(lat2_r) -
         math.sin(lat1_r) * math.cos(lat2_r) * math.cos(dlon))
    return (math.degrees(math.atan2(x, y)) + 360) % 360


def wind_upwind_factor(
    grid_lat: float, grid_lon: float,
    station_lat: float, station_lon: float,
    wind_dir_from: float,
    alpha: float = WIND_ALPHA,
) -> float:
    """
    Korekta wiatrowa IDW — implementacja koncepcji z Liang et al. (2018).

    Logika: jeśli wiatr wieje z kierunku X, to zanieczyszczenia transportowane
    są w kierunku X+180°. Stacja znajdująca się POD WIATR (upwind) od punktu
    siatki ma większy wpływ na wartość w tym punkcie.

    wind_dir_from: kierunek SKĄD wieje wiatr (meteorologiczna konwencja)
    bearing p→s: kierunek od punktu siatki do stacji

    Jeśli bearing p→s ≈ wind_dir_from → stacja jest po stronie skąd wieje wiatr
    → cząstki z tej stacji dotrą do punktu → wyższy wpływ.
    """
    b = bearing(grid_lat, grid_lon, station_lat, station_lon)
    angle_diff = abs(b - wind_dir_from) % 360
    if angle_diff > 180:
        angle_diff = 360 - angle_diff
    # cos(0°) = 1.0 (stacja dokładnie pod wiatr), cos(180°) = -1.0
    cos_factor = math.cos(math.radians(angle_diff))
    return 1.0 + alpha * max(0.0, cos_factor)


def land_use_factor(lat: float, lon: float) -> float:
    """Mnożnik land-use: gęsta zabudowa → wyższe PM, zieleń/góry → niższe."""
    for (lat_min, lat_max, lon_min, lon_max), factor in LAND_USE_FACTORS.items():
        if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
            return factor
    return 1.0  # obszar neutralny


# ─── Interpolacja ─────────────────────────────────────────────────────────────

def wind_adjusted_idw(
    grid_lat: float,
    grid_lon: float,
    stations: list[StationReading],
    wind: WindData,
    pollutant: str = "pm25",
    power: float = IDW_POWER,
) -> tuple[Optional[float], float]:
    """
    Oblicza szacowaną wartość PM w punkcie (grid_lat, grid_lon).

    Zwraca: (wartość PM, confidence [0–1])
    confidence ≈ 1/(1 + min_distance_km) → blisko stacji: wysoka pewność
    """
    # Filtruj stacje z danymi dla wybranego pollutantu
    valid = [s for s in stations if getattr(s, pollutant) is not None]
    if not valid:
        return None, 0.0

    weights = []
    values = []
    min_dist_km = float("inf")

    for s in valid:
        dist_km = haversine(grid_lat, grid_lon, s.lat, s.lon)
        min_dist_km = min(min_dist_km, dist_km)

        # Konwersja do stopni (przybliżona) dla minimalnego progu
        dist_deg = max(dist_km / 111.0, MIN_DIST_DEG)

        # Klasyczna waga IDW
        w = 1.0 / (dist_deg ** power)

        # Korekta wiatrowa (anizotropia przestrzenna)
        if wind.speed_ms > 0.5:  # tylko przy wietrze > 0.5 m/s
            w *= wind_upwind_factor(
                grid_lat, grid_lon, s.lat, s.lon,
                wind.direction_deg,
                alpha=WIND_ALPHA * min(wind.speed_ms / 5.0, 1.0),  # skaluj z prędkością
            )

        weights.append(w)
        values.append(getattr(s, pollutant))

    total_w = sum(weights)
    if total_w == 0:
        return None, 0.0

    interpolated = sum(w * v for w, v in zip(weights, values)) / total_w

    # Korekta land-use
    interpolated *= land_use_factor(grid_lat, grid_lon)

    # Confidence: odwrotna odległość do najbliższej stacji
    # 0 km → conf=1.0 | 10 km → conf≈0.5 | 50 km → conf≈0.17
    confidence = 1.0 / (1.0 + min_dist_km / 10.0)

    return round(interpolated, 1), round(confidence, 3)


# ─── Główna funkcja ───────────────────────────────────────────────────────────

async def compute_enhanced_grid(
    grid_rows: int = 35,
    grid_cols: int = 40,
    bbox: Optional[dict] = None,
) -> EnhancedGrid:
    """
    Główna funkcja trybu Enhance. Wynik cachowany w SQLite przez 30 minut.
    Stacje i wiatr mają osobne in-process cache 10 min.
    """
    import json
    from src.models.database import get_cached_api_response, save_cached_api_response

    if bbox is None:
        bbox = NS_BBOX

    cache_key = f"enhance_grid_{grid_rows}_{grid_cols}_{bbox['lat_min']}_{bbox['lon_min']}"
    cached_raw = get_cached_api_response(cache_key, max_age_seconds=1800)
    if cached_raw is not None:
        # Odbuduj EnhancedGrid z JSON
        w = cached_raw["wind"]
        wind_obj = WindData(
            speed_ms=w["speed_ms"], direction_deg=w["direction_deg"],
            temperature_c=w["temperature_c"], humidity_pct=w["humidity_pct"],
            source=w["source"],
        )
        stations_obj = [
            StationReading(
                station_id=s["station_id"], name=s["name"],
                lat=s["lat"], lon=s["lon"],
                pm25=s["pm25"], pm10=s["pm10"], source=s["source"],
            )
            for s in cached_raw["stations"]
        ]
        return EnhancedGrid(
            lats=cached_raw["lats"], lons=cached_raw["lons"],
            pm25=cached_raw["pm25"], pm10=cached_raw["pm10"],
            confidence=cached_raw["confidence"],
            wind=wind_obj, stations=stations_obj,
            grid_shape=tuple(cached_raw["grid_shape"]),
            bbox=cached_raw["bbox"],
            algorithm=cached_raw["algorithm"],
        )

    # Równoległe pobieranie danych (z własnymi cache 10 min)
    wind, stations = await asyncio.gather(
        fetch_wind_data(),
        fetch_station_readings(),
    )

    # Siatka punktów
    lats = np.linspace(bbox["lat_min"], bbox["lat_max"], grid_rows).tolist()
    lons = np.linspace(bbox["lon_min"], bbox["lon_max"], grid_cols).tolist()

    pm25_grid = []
    pm10_grid = []
    conf_grid = []

    for lat in lats:
        pm25_row, pm10_row, conf_row = [], [], []
        for lon in lons:
            pm25_val, conf = wind_adjusted_idw(lat, lon, stations, wind, "pm25")
            pm10_val, _ = wind_adjusted_idw(lat, lon, stations, wind, "pm10")
            pm25_row.append(pm25_val)
            pm10_row.append(pm10_val)
            conf_row.append(conf)

        pm25_grid.append(pm25_row)
        pm10_grid.append(pm10_row)
        conf_grid.append(conf_row)

    algo = ("Wind-Adjusted IDW (Han et al. 2023, Section 4.1.1) + "
            "Land-Use Correction + Liang et al. 2018 anisotropy")

    grid = EnhancedGrid(
        lats=lats, lons=lons,
        pm25=pm25_grid, pm10=pm10_grid, confidence=conf_grid,
        wind=wind, stations=stations,
        grid_shape=(grid_rows, grid_cols),
        bbox=bbox, algorithm=algo,
    )

    # Zapisz do SQLite cache
    try:
        save_cached_api_response(cache_key, {
            "lats": lats, "lons": lons,
            "pm25": pm25_grid, "pm10": pm10_grid, "confidence": conf_grid,
            "grid_shape": [grid_rows, grid_cols],
            "bbox": bbox, "algorithm": algo,
            "wind": {
                "speed_ms": wind.speed_ms, "direction_deg": wind.direction_deg,
                "temperature_c": wind.temperature_c, "humidity_pct": wind.humidity_pct,
                "source": wind.source,
            },
            "stations": [
                {"station_id": s.station_id, "name": s.name,
                 "lat": s.lat, "lon": s.lon,
                 "pm25": s.pm25, "pm10": s.pm10, "source": s.source}
                for s in stations
            ],
        })
    except Exception as e:
        import logging as _log
        _log.getLogger(__name__).warning("Błąd zapisu enhance cache: %s", e)

    return grid
