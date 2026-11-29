"""
Konfiguracja aplikacji — czytana z .env
"""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── API Keys ──────────────────────────────────────────────────────────────
    # GIOŚ i Open-Meteo: bez klucza
    airly_api_key: str = ""          # https://developer.airly.org/ — darmowe dla edu
    aqicn_token: str = ""            # https://aqicn.org/data-platform/token/ — darmowe
    openai_api_key: str = ""         # opcjonalne — do LLM nudges
    groq_api_key: str = ""           # opcjonalne — darmowa alternatywa dla OpenAI
    admin_mode: bool = True          # domyślnie włączony tryb administratora

    # ── Nowy Sącz ─────────────────────────────────────────────────────────────
    ns_lat: float = 49.6247
    ns_lon: float = 20.7122
    gios_station_id: int = 426       # stacja ul. Nadbrzeżna

    # ── Modele ────────────────────────────────────────────────────────────────
    chronos_model: str = "amazon/chronos-t5-small"   # mały i szybki
    forecast_horizon: int = 48       # godziny naprzód
    use_chronos: bool = True         # False = fallback na sklearn

    # ── Cache ─────────────────────────────────────────────────────────────────
    cache_ttl_seconds: int = 600     # 10 minut

    class Config:
        env_file = ".env"


settings = Settings()
