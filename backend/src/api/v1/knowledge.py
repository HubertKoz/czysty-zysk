"""
Baza Wiedzy (KnowledgePage) + Eko-Asystent RAG (globalny chat) — wszystkie endpointy.

Trasy:
  GET  /knowledge/articles            — lista artykułów (z opcjonalnym filtrem kategorii)
  GET  /knowledge/articles/{id}       — pełna treść artykułu
  GET  /knowledge/articles/{id}/images/{filename} — grafiki artykułu
  GET  /knowledge/categories          — dostępne kategorie
  GET  /knowledge/quiz/{id}           — pytania quizowe dla artykułu
  POST /knowledge/quiz/{id}/submit    — weryfikacja odpowiedzi i naliczanie monet
  GET  /knowledge/chat                — Eko-Asystent RAG
"""

from fastapi import APIRouter
from src.controllers.knowledge import (
    get_articles_controller,
    get_article_controller,
    get_article_image_controller,
    get_categories_controller,
    get_quiz_controller,
    submit_quiz_controller,
    ask_rag_controller,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


# ── Artykuły ──────────────────────────────────────────────────────────────────

@router.get("/articles")
async def list_articles(category: str | None = None):
    """Lista artykułów z bazy SQLite. Opcjonalny filtr kategorii."""
    return get_articles_controller(category)


@router.get("/articles/{article_id}")
async def get_article(article_id: str):
    """Pełna treść artykułu."""
    return get_article_controller(article_id)


@router.get("/articles/{article_id}/images/{filename}")
async def get_article_image(article_id: str, filename: str):
    """Grafiki binarne artykułu przechowywane w SQLite."""
    return get_article_image_controller(article_id, filename)


@router.get("/categories")
async def get_categories():
    """Lista kategorii artykułów."""
    return get_categories_controller()


# ── Quiz ──────────────────────────────────────────────────────────────────────

@router.get("/quiz/{article_id}")
async def get_quiz(article_id: str):
    """Pytania quizowe generowane przez AI dla danego artykułu."""
    return await get_quiz_controller(article_id)


@router.post("/quiz/{article_id}/submit")
async def submit_quiz(article_id: str, answers: dict):
    """Weryfikuje odpowiedzi i zwraca wynik wraz z liczbą zarobionych Eko-Coinów."""
    return await submit_quiz_controller(article_id, answers.get("answers", []))


# ── Eko-Asystent RAG ──────────────────────────────────────────────────────────

@router.get("/chat")
async def chat_rag(query: str):
    """
    Eko-Asystent oparty o RAG.
    Odpowiada na pytania o jakość powietrza, opierając się na treści artykułów z bazy wiedzy.
    """
    return ask_rag_controller(query)
