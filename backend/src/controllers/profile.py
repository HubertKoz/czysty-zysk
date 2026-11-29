"""
Kontroler biznesowy dla profilu użytkownika i gamifikacji.
Dane profilu są trwale przechowywane w SQLite (tabela profiles).
"""

from datetime import datetime
from src.models.database import (
    get_profile_from_db,
    upsert_profile_to_db,
    get_all_profiles_for_leaderboard,
    get_total_coins_from_db,
)

# ── Stałe domenowe ─────────────────────────────────────────────────────────────

ACHIEVEMENTS_TEMPLATE = [
    {
        "id": "eko_traveler",
        "name": "Eko-Traveler",
        "icon": "🚌",
        "description": "Korzystaj z komunikacji miejskiej",
        "levels": [
            {"label": "Brązowy", "requirement": 3,  "coins": 30},
            {"label": "Srebrny", "requirement": 7,  "coins": 70},
            {"label": "Złoty",   "requirement": 30, "coins": 200},
        ],
    },
    {
        "id": "zielone_serce",
        "name": "Zielone Serce",
        "icon": "🌱",
        "description": "Udział w akcjach ekologicznych",
        "levels": [
            {"label": "Brązowy", "requirement": 1,  "coins": 150},
            {"label": "Srebrny", "requirement": 5,  "coins": 400},
            {"label": "Złoty",   "requirement": 15, "coins": 1000},
        ],
    },
    {
        "id": "madra_glowa",
        "name": "Mądra Głowa",
        "icon": "🎓",
        "description": "Ukończ kursy w Bazie Wiedzy",
        "levels": [
            {"label": "Brązowy", "requirement": 1, "coins": 50},
            {"label": "Srebrny", "requirement": 3, "coins": 150},
            {"label": "Złoty",   "requirement": 5, "coins": 350},
        ],
    },
    {
        "id": "stop_kopciuchom",
        "name": "Stop Kopciuchom",
        "icon": "🔥",
        "description": "Wymień piec lub pomóż innemu",
        "levels": [
            {"label": "Brązowy", "requirement": 1, "coins": 500},
            {"label": "Srebrny", "requirement": 3, "coins": 1500},
            {"label": "Złoty",   "requirement": 5, "coins": 5000},
        ],
    },
]

RANKS = [
    (0,     "Eko-Nowicjusz"),
    (500,   "Eko-Mieszkaniec"),
    (1500,  "Eko-Szlachcic"),
    (3000,  "Eko-Rycerz"),
    (6000,  "Eko-Strażnik"),
    (12000, "Eko-Lider Małopolski"),
]

# Seed dla leaderboardu — zawsze widoczni gracze NPC gdy brakuje prawdziwych
_LEADERBOARD_SEED = [
    {"name": "EkoLider_NS",     "coins": 12_450, "district": "Śródmieście"},
    {"name": "AnnaZ_Kamienica", "coins": 9_870,  "district": "Kamienica"},
    {"name": "PiotrEko",        "coins": 8_230,  "district": "Biegonice"},
    {"name": "KasztelankaMPEC", "coins": 7_100,  "district": "Śródmieście"},
    {"name": "ZielonaFalka",    "coins": 6_440,  "district": "Falkowa"},
    {"name": "WiktoriaWK",      "coins": 5_980,  "district": "Wólki"},
    {"name": "SmogFighter99",   "coins": 5_210,  "district": "Zawada"},
    {"name": "EkoSadecczanka",  "coins": 4_870,  "district": "Kaduk"},
    {"name": "CzystePowietrze", "coins": 4_200,  "district": "Biegonice"},
    {"name": "TomekZPiwnicy",   "coins": 3_950,  "district": "Śródmieście"},
]

_COMMUNITY_STATS_BASE = {
    "furnaces_replaced": 142,
    "mpk_trips": 4_217,
    "co2_kg_saved": 12_400,
    "trees_equivalent": 620,
}

# ── Funkcje pomocnicze ─────────────────────────────────────────────────────────

def _get_rank(coins: int) -> str:
    rank = RANKS[0][1]
    for threshold, label in RANKS:
        if coins >= threshold:
            rank = label
    return rank


def _default_profile(session_id: str) -> dict:
    return {
        "session_id": session_id,
        "name": "Mieszkaniec_NS",
        "district": "Nowy Sącz",
        "coins": 0,
        "exp": 0,
        "completed_articles": [],
        "transactions": [],
        "achievement_progress": {a["id"]: 0 for a in ACHIEVEMENTS_TEMPLATE},
        "created_at": datetime.now().isoformat(),
    }


def _build_achievements(profile: dict) -> list[dict]:
    achievements = []
    for a in ACHIEVEMENTS_TEMPLATE:
        progress = profile["achievement_progress"].get(a["id"], 0)
        current_level = -1
        next_level = a["levels"][0] if a["levels"] else None
        for i, lvl in enumerate(a["levels"]):
            if progress >= lvl["requirement"]:
                current_level = i
                next_level = a["levels"][i + 1] if i + 1 < len(a["levels"]) else None
        achievements.append({
            "id": a["id"],
            "name": a["name"],
            "icon": a["icon"],
            "description": a["description"],
            "progress": progress,
            "current_level": current_level,
            "current_level_label": a["levels"][current_level]["label"] if current_level >= 0 else None,
            "next_level": next_level,
            "unlocked": current_level >= 0,
        })
    return achievements


def _ensure_profile(session_id: str) -> dict:
    """Zwraca profil z SQLite — tworzy i zapisuje domyślny jeśli nie istnieje."""
    profile = get_profile_from_db(session_id)
    if profile is None:
        profile = _default_profile(session_id)
        upsert_profile_to_db(profile)
    return profile


# ── Kontrolery ─────────────────────────────────────────────────────────────────

def get_profile_controller(session_id: str) -> dict:
    profile = _ensure_profile(session_id)
    return {
        "session_id": session_id,
        "name": profile["name"],
        "district": profile["district"],
        "coins": profile["coins"],
        "exp": profile["exp"],
        "rank": _get_rank(profile["coins"]),
        "completed_articles": profile["completed_articles"],
        "transactions": profile["transactions"][-10:],
        "achievements": _build_achievements(profile),
        "tree_stage": min(int(profile["coins"] / 500), 7),
    }


def add_coins_controller(session_id: str, coins: int, reason: str, article_id: str | None) -> dict:
    profile = _ensure_profile(session_id)

    if article_id and article_id in profile["completed_articles"]:
        return {"error": "Artykuł już ukończony — punkty przyznane tylko raz", "coins": profile["coins"]}

    profile["coins"] += coins
    profile["exp"]   += coins
    profile["transactions"].append({
        "timestamp": datetime.now().isoformat(),
        "coins": coins,
        "reason": reason,
    })

    if article_id:
        profile["completed_articles"].append(article_id)
        profile["achievement_progress"]["madra_glowa"] = len(profile["completed_articles"])

    upsert_profile_to_db(profile)

    return {
        "coins": profile["coins"],
        "exp": profile["exp"],
        "rank": _get_rank(profile["coins"]),
        "new_coins": coins,
    }


def update_profile_controller(session_id: str, name: str | None, district: str | None) -> dict:
    profile = _ensure_profile(session_id)
    if name is not None:
        profile["name"] = name[:30]
    if district is not None:
        profile["district"] = district
    upsert_profile_to_db(profile)
    return {"ok": True}


def get_leaderboard_controller(session_id: str) -> dict:
    profile = _ensure_profile(session_id)

    # Prawdziwi gracze z SQLite
    real_players = get_all_profiles_for_leaderboard()

    # Połącz seed NPC z prawdziwymi graczami i posortuj
    seed_names = {p["name"] for p in real_players}
    combined = list(real_players) + [s for s in _LEADERBOARD_SEED if s["name"] not in seed_names]
    combined.sort(key=lambda p: p["coins"], reverse=True)

    board = [
        {"rank": i + 1, "name": p["name"], "coins": p["coins"], "district": p["district"]}
        for i, p in enumerate(combined[:10])
    ]

    player_coins = profile["coins"]
    player_rank  = sum(1 for p in combined if p["coins"] > player_coins) + 1

    return {
        "global": board,
        "player": {
            "rank": player_rank,
            "name": profile["name"],
            "coins": player_coins,
            "district": profile["district"],
        },
    }


def get_community_stats_controller() -> dict:
    total_coins = get_total_coins_from_db()
    return {**_COMMUNITY_STATS_BASE, "total_coins": total_coins}
