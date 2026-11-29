"""
Moduł obsługi relacyjnej bazy danych (SQLite) zlokalizowany w src/models/.
Przechowuje artykuły, słowa kluczowe oraz ich powiązane obrazy.
"""

import os
import sqlite3
import json
from datetime import datetime
from typing import Optional

# Ścieżka do pliku bazy danych w folderze data/
DB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data"))
DB_PATH = os.path.join(DB_DIR, "smog_atlas.db")

def get_db_connection():
    """Tworzy i zwraca połączenie z bazą SQLite z włączoną obsługą kluczy obcych."""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Inicjalizuje schemat bazy danych z kolumną keywords i tabelą cache API."""
    conn = get_db_connection()
    try:
        # Tabela artykułów z kolumną keywords
        conn.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                read_time INTEGER NOT NULL,
                coins INTEGER NOT NULL,
                summary TEXT NOT NULL,
                content TEXT NOT NULL,
                keywords TEXT,
                quiz_fallback TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        # Tabela powiązanych grafik / obrazków
        conn.execute("""
            CREATE TABLE IF NOT EXISTS article_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                article_id TEXT NOT NULL,
                filename TEXT NOT NULL,
                image_bytes BLOB NOT NULL,
                content_type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (article_id) REFERENCES articles(id) ON DELETE CASCADE,
                UNIQUE(article_id, filename)
            );
        """)
        # Tabela buforowania (cache) zapytań do zewnętrznych API
        conn.execute("""
            CREATE TABLE IF NOT EXISTS api_cache (
                cache_key TEXT PRIMARY KEY,
                response_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)
        # Tabela zsynchronizowanych godzinnych odczytów i parametrów klimatycznych
        conn.execute("""
            CREATE TABLE IF NOT EXISTS historical_measurements (
                timestamp TEXT PRIMARY KEY,
                pm25 REAL,
                pm10 REAL,
                temperature REAL,
                windspeed REAL,
                humidity REAL,
                pressure REAL,
                source TEXT NOT NULL
            );
        """)
        # Tabela profili użytkowników i gamifikacji
        conn.execute("""
            CREATE TABLE IF NOT EXISTS profiles (
                session_id TEXT PRIMARY KEY,
                name TEXT NOT NULL DEFAULT 'Mieszkaniec_NS',
                district TEXT NOT NULL DEFAULT 'Nowy Sącz',
                coins INTEGER NOT NULL DEFAULT 0,
                exp INTEGER NOT NULL DEFAULT 0,
                completed_articles TEXT NOT NULL DEFAULT '[]',
                transactions TEXT NOT NULL DEFAULT '[]',
                achievement_progress TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL
            );
        """)
        conn.commit()
    finally:
        conn.close()

def save_article(article_data: dict):
    """
    Zapisuje lub aktualizuje artykuł w bazie danych (w tym keywords).
    """
    conn = get_db_connection()
    try:
        quiz = article_data.get("quiz_fallback", [])
        if not isinstance(quiz, str):
            quiz_str = json.dumps(quiz)
        else:
            quiz_str = quiz

        keywords = article_data.get("keywords", [])
        if not isinstance(keywords, str):
            keywords_str = json.dumps(keywords)
        else:
            keywords_str = keywords

        conn.execute("""
            INSERT INTO articles (id, title, category, difficulty, read_time, coins, summary, content, keywords, quiz_fallback)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                title = excluded.title,
                category = excluded.category,
                difficulty = excluded.difficulty,
                read_time = excluded.read_time,
                coins = excluded.coins,
                summary = excluded.summary,
                content = excluded.content,
                keywords = excluded.keywords,
                quiz_fallback = excluded.quiz_fallback;
        """, (
            article_data["id"],
            article_data["title"],
            article_data["category"],
            article_data["difficulty"],
            article_data["read_time"],
            article_data["coins"],
            article_data["summary"],
            article_data["content"],
            keywords_str,
            quiz_str
        ))
        conn.commit()
    finally:
        conn.close()

def save_article_image(article_id: str, filename: str, image_bytes: bytes, content_type: str):
    """Zapisuje lub aktualizuje binarną grafikę przypisaną do artykułu."""
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO article_images (article_id, filename, image_bytes, content_type)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(article_id, filename) DO UPDATE SET
                image_bytes = excluded.image_bytes,
                content_type = excluded.content_type;
        """, (article_id, filename, image_bytes, content_type))
        conn.commit()
    finally:
        conn.close()

def get_articles_from_db(category: str = None) -> list[dict]:
    """Pobiera listę wszystkich artykułów z bazy danych z opcjonalnym filtrem kategorii."""
    conn = get_db_connection()
    try:
        if category:
            cursor = conn.execute("SELECT * FROM articles WHERE category = ? ORDER BY created_at DESC", (category,))
        else:
            cursor = conn.execute("SELECT * FROM articles ORDER BY created_at DESC")
        
        rows = cursor.fetchall()
        articles = []
        for r in rows:
            article = dict(r)
            try:
                article["quiz_fallback"] = json.loads(article["quiz_fallback"])
            except Exception:
                article["quiz_fallback"] = []
            try:
                article["keywords"] = json.loads(article["keywords"]) if article.get("keywords") else []
            except Exception:
                article["keywords"] = []
            articles.append(article)
        return articles
    finally:
        conn.close()

def get_article_from_db(article_id: str) -> dict | None:
    """Pobiera pojedynczy artykuł z bazy danych."""
    conn = get_db_connection()
    try:
        cursor = conn.execute("SELECT * FROM articles WHERE id = ?", (article_id,))
        row = cursor.fetchone()
        if not row:
            return None
        article = dict(row)
        try:
            article["quiz_fallback"] = json.loads(article["quiz_fallback"])
        except Exception:
            article["quiz_fallback"] = []
        try:
            article["keywords"] = json.loads(article["keywords"]) if article.get("keywords") else []
        except Exception:
            article["keywords"] = []
        return article
    finally:
        conn.close()

def get_article_image_from_db(article_id: str, filename: str) -> dict | None:
    """Pobiera binarną grafikę przypisaną do artykułu."""
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "SELECT image_bytes, content_type FROM article_images WHERE article_id = ? AND filename = ?",
            (article_id, filename)
        )
        row = cursor.fetchone()
        if not row:
            return None
        return dict(row)
    finally:
        conn.close()

# ─── API Caching System ────────────────────────────────────────────────────────

def get_cached_api_response(cache_key: str, max_age_seconds: int) -> Optional[dict | list]:
    """
    Pobiera zapisany w bazie cache dla podanego klucza API, jeśli nie wygasł.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "SELECT response_json, updated_at FROM api_cache WHERE cache_key = ?",
            (cache_key,)
        )
        row = cursor.fetchone()
        if not row:
            return None
        
        updated_at_str = row["updated_at"]
        try:
            updated_at = datetime.strptime(updated_at_str, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                updated_at = datetime.fromisoformat(updated_at_str)
            except Exception:
                return None
                
        age_seconds = (datetime.now() - updated_at).total_seconds()
        if age_seconds <= max_age_seconds:
            return json.loads(row["response_json"])
        return None
    except Exception:
        return None
    finally:
        conn.close()

def save_cached_api_response(cache_key: str, data: dict | list):
    """
    Zapisuje lub aktualizuje buforowaną odpowiedź API w SQLite.
    """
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

# ─── Zunifikowane Pomiary Historyczne (SQLite Cache) ──────────────────────────

def upsert_historical_measurement(data: dict):
    """
    Zapisuje lub aktualizuje godzinny odczyt historyczny w SQLite.
    """
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO historical_measurements (timestamp, pm25, pm10, temperature, windspeed, humidity, pressure, source)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(timestamp) DO UPDATE SET
                pm25 = COALESCE(excluded.pm25, pm25),
                pm10 = COALESCE(excluded.pm10, pm10),
                temperature = COALESCE(excluded.temperature, temperature),
                windspeed = COALESCE(excluded.windspeed, windspeed),
                humidity = COALESCE(excluded.humidity, humidity),
                pressure = COALESCE(excluded.pressure, pressure),
                source = excluded.source;
        """, (
            data["timestamp"],
            data.get("pm25"),
            data.get("pm10"),
            data.get("temperature"),
            data.get("windspeed"),
            data.get("humidity"),
            data.get("pressure"),
            data["source"]
        ))
        conn.commit()
    finally:
        conn.close()

def get_measurement_for_hour(hour_str: str) -> dict | None:
    """Zwraca pomiar dla konkretnej godziny (format 'YYYY-MM-DD HH:00:00') lub None."""
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT * FROM historical_measurements WHERE timestamp = ?",
            (hour_str,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_historical_measurements_range(start_time: str, end_time: str) -> list[dict]:
    """
    Pobiera pomiary z tabeli historical_measurements z wybranego zakresu czasowego.
    """
    conn = get_db_connection()
    try:
        cursor = conn.execute(
            "SELECT * FROM historical_measurements WHERE timestamp >= ? AND timestamp <= ? ORDER BY timestamp ASC",
            (start_time, end_time)
        )
        return [dict(r) for r in cursor.fetchall()]
    finally:
        conn.close()

def get_training_measurements(min_rows: int = 48) -> list[dict]:
    """
    Pobiera rekordy do trenowania modelu ML — tylko wiersze ze wszystkimi kluczowymi polami.
    Priorytetyzuje dane z past_week_sync i current_sync (realne odczyty GIOŚ/Airly).
    Jeśli takich danych jest mniej niż min_rows, uzupełnia się danymi z historical_sync.
    """
    conn = get_db_connection()
    try:
        # Dane realne (GIOŚ/Airly): past_week + current
        cursor = conn.execute(
            """
            SELECT * FROM historical_measurements
            WHERE pm25 IS NOT NULL AND temperature IS NOT NULL
              AND windspeed IS NOT NULL AND humidity IS NOT NULL
              AND source IN ('past_week_sync', 'current_sync')
            ORDER BY timestamp DESC LIMIT 500
            """
        )
        real_rows = [dict(r) for r in cursor.fetchall()]

        if len(real_rows) >= min_rows:
            return real_rows

        # Uzupełnienie danymi historycznymi (predykowanymi ERA5 + ML)
        cursor = conn.execute(
            """
            SELECT * FROM historical_measurements
            WHERE pm25 IS NOT NULL AND temperature IS NOT NULL
              AND windspeed IS NOT NULL AND humidity IS NOT NULL
              AND source = 'historical_sync'
            ORDER BY RANDOM() LIMIT 500
            """
        )
        hist_rows = [dict(r) for r in cursor.fetchall()]
        return real_rows + hist_rows
    finally:
        conn.close()

# ─── Profile użytkowników ─────────────────────────────────────────────────────

def _deserialize_profile(row: dict) -> dict:
    row["completed_articles"]    = json.loads(row["completed_articles"])
    row["transactions"]          = json.loads(row["transactions"])
    row["achievement_progress"]  = json.loads(row["achievement_progress"])
    return row

def get_profile_from_db(session_id: str) -> dict | None:
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT * FROM profiles WHERE session_id = ?", (session_id,)
        ).fetchone()
        return _deserialize_profile(dict(row)) if row else None
    finally:
        conn.close()

def upsert_profile_to_db(profile: dict):
    conn = get_db_connection()
    try:
        conn.execute("""
            INSERT INTO profiles
                (session_id, name, district, coins, exp,
                 completed_articles, transactions, achievement_progress, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                name                 = excluded.name,
                district             = excluded.district,
                coins                = excluded.coins,
                exp                  = excluded.exp,
                completed_articles   = excluded.completed_articles,
                transactions         = excluded.transactions,
                achievement_progress = excluded.achievement_progress;
        """, (
            profile["session_id"],
            profile["name"],
            profile["district"],
            profile["coins"],
            profile["exp"],
            json.dumps(profile["completed_articles"]),
            json.dumps(profile["transactions"]),
            json.dumps(profile["achievement_progress"]),
            profile["created_at"],
        ))
        conn.commit()
    finally:
        conn.close()

def get_all_profiles_for_leaderboard() -> list[dict]:
    conn = get_db_connection()
    try:
        rows = conn.execute(
            "SELECT session_id, name, district, coins FROM profiles ORDER BY coins DESC LIMIT 50"
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_total_coins_from_db() -> int:
    conn = get_db_connection()
    try:
        row = conn.execute("SELECT COALESCE(SUM(coins), 0) AS total FROM profiles").fetchone()
        return int(row["total"])
    finally:
        conn.close()


# Inicjalizujemy bazę danych przy załadowaniu modułu
init_db()
