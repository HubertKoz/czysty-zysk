"""
Trasy API dla profilu użytkownika i gamifikacji.
Zasada: ZERO logiki biznesowej — każdy endpoint deleguje do kontrolera.
"""

from fastapi import APIRouter, HTTPException
from src.controllers.profile import (
    get_profile_controller,
    add_coins_controller,
    update_profile_controller,
    get_leaderboard_controller,
    get_community_stats_controller,
)

router = APIRouter(prefix="/profile", tags=["profile"])


@router.get("/community/stats")
async def get_community_stats():
    """Globalne statystyki społeczności."""
    return get_community_stats_controller()


@router.get("/{session_id}")
async def get_profile(session_id: str):
    """Profil użytkownika z osiągnięciami i rangą."""
    return get_profile_controller(session_id)


@router.post("/{session_id}/add-coins")
async def add_coins(session_id: str, body: dict):
    """
    Dodaj Eko-Coiny do portfela.
    Body: {"coins": int, "reason": str, "article_id": str | null}
    """
    result = add_coins_controller(
        session_id=session_id,
        coins=int(body.get("coins", 0)),
        reason=body.get("reason", "Nieznana aktywność"),
        article_id=body.get("article_id"),
    )
    if "error" in result:
        raise HTTPException(409, result["error"])
    return result


@router.patch("/{session_id}/update")
async def update_profile(session_id: str, body: dict):
    """Aktualizuj dane profilu (imię, dzielnica)."""
    return update_profile_controller(
        session_id=session_id,
        name=body.get("name"),
        district=body.get("district"),
    )


@router.get("/{session_id}/leaderboard")
async def get_leaderboard(session_id: str):
    """Ranking lokalny i pozycja gracza."""
    return get_leaderboard_controller(session_id)
