"""
Kontroler biznesowy dla bazy wiedzy i agenta RAG.
Pobiera dane ze src/models/database.py oraz wywołuje serwis RAG z src/services/rag.py.
"""

from fastapi import HTTPException, Response
from src.models.knowledge import generate_quiz_llm
from src.models.database import (
    get_articles_from_db,
    get_article_from_db,
    get_article_image_from_db
)
from src.services.rag import ask_rag_agent
from src.config import settings

# Wewnętrzny cache quizów
_quiz_cache = {}

def get_articles_controller(category: str = None):
    articles = get_articles_from_db(category)
    return [
        {
            "id": a["id"],
            "title": a["title"],
            "category": a["category"],
            "difficulty": a["difficulty"],
            "read_time": a["read_time"],
            "coins": a["coins"],
            "summary": a["summary"],
        }
        for a in articles
    ]

def get_article_controller(article_id: str):
    article = get_article_from_db(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Artykuł nie znaleziony")
    return {
        "id": article["id"],
        "title": article["title"],
        "category": article["category"],
        "difficulty": article["difficulty"],
        "read_time": article["read_time"],
        "coins": article["coins"],
        "content": article["content"],
    }

def get_article_image_controller(article_id: str, filename: str):
    img_data = get_article_image_from_db(article_id, filename)
    if not img_data:
        raise HTTPException(status_code=404, detail="Grafika nie znaleziona w bazie")
    return Response(content=img_data["image_bytes"], media_type=img_data["content_type"])

async def get_quiz_controller(article_id: str):
    article = get_article_from_db(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Artykuł nie znaleziony")

    if article_id not in _quiz_cache:
        questions = await generate_quiz_llm(article_id)
        if not questions:
            questions = article.get("quiz_fallback", [])
        _quiz_cache[article_id] = questions

    questions = _quiz_cache[article_id]
    return {
        "article_id": article_id,
        "questions": [
            {"question": q["question"], "options": q["options"]}
            for q in questions
        ],
    }

async def submit_quiz_controller(article_id: str, answers: list):
    article = get_article_from_db(article_id)
    if not article:
        raise HTTPException(status_code=404, detail="Artykuł nie znaleziony")

    if article_id not in _quiz_cache:
        await get_quiz_controller(article_id)

    questions = _quiz_cache[article_id]

    results = []
    correct_count = 0
    for i, q in enumerate(questions):
        user_ans = answers[i] if i < len(answers) else -1
        is_correct = user_ans == q["correct"]
        if is_correct:
            correct_count += 1
        results.append({
            "correct": is_correct,
            "correct_index": q["correct"],
            "explanation": q.get("explanation", ""),
        })

    score_pct = correct_count / len(questions) if questions else 0
    coins_earned = article["coins"] if score_pct == 1.0 else (
        article["coins"] // 2 if score_pct >= 0.67 else 0
    )

    return {
        "correct_count": correct_count,
        "total": len(questions),
        "score_pct": round(score_pct * 100),
        "coins_earned": coins_earned,
        "results": results,
        "passed": score_pct >= 0.67,
    }

def get_categories_controller():
    articles = get_articles_from_db()
    cats = sorted(set(a["category"] for a in articles))
    labels = {
        "zdrowie": "🏥 Zdrowie",
        "finanse": "💰 Finanse i Dotacje",
        "nauka": "🔬 Nauka",
        "technologie": "⚡ Technologie",
        "ekologia": "🌱 Ekologia",
        "ciekawostki-naukowe": "🔬 Ciekawostki",
        "poradniki": "📘 Poradniki",
        "zdrowie-i-medycyna": "🏥 Zdrowie",
        "finanse-i-dotacje": "💰 Dotacje",
    }
    return [{"id": c, "label": labels.get(c, c.capitalize().replace("-", " "))} for c in cats]

def ask_rag_controller(query: str):
    """Odpytuje agenta RAG (z wyszukiwaniem po słowach kluczowych i fallbackiem)."""
    if not query or len(query.strip()) < 3:
        raise HTTPException(status_code=400, detail="Zapytanie musi mieć co najmniej 3 znaki")
    return ask_rag_agent(query)

def trigger_admin_import_controller():
    if not settings.admin_mode:
        raise HTTPException(status_code=403, detail="Tryb administratora (ADMIN_MODE) jest wyłączony")
    
    try:
        from import_articles import import_all_articles
        import_all_articles()
        return {"status": "success", "detail": "Baza wiedzy została pomyślnie zaimportowana"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Błąd importowania: {str(e)}")
