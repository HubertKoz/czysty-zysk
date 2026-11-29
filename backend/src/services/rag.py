"""
Serwis RAG (Retrieval-Augmented Generation) — Smog Atlas.
Zaimplementowany za pomocą wzorca State-Graph (LangGraph style) z dwustopniowym
wyszukiwaniem: 1. po słowach kluczowych (keywords), 2. fallback po słowach w tekście.
"""

import httpx
import json
import re
from src.config import settings
from src.models.database import get_articles_from_db

# Lista typowych polskich słów funkcyjnych (stop-words), które odrzucamy przy ekstrakcji słów kluczowych z zapytania
STOP_WORDS = {
    "w", "z", "o", "na", "do", "i", "a", "lub", "czy", "dla", "od", "pod", "nad", "po", "ze", "we", "co", "jak", "ile", "ten", "ta", "to", "jest", "sa", "byc", "mieć", "miec", "go", "za", "sie", "się"
}

class RAGState:
    """Reprezentuje stan maszyny stanowej (State Graph) asystenta RAG."""
    def __init__(self, query: str):
        self.query = query
        self.query_keywords = []
        self.retrieved_articles = []
        self.retrieved_by = None  # 'keywords' | 'text_fallback' | None
        self.response = ""
        self.sources = []

class RAGStateGraph:
    """
    State Graph Agent (LangGraph style) sterujący przepływem pobierania i generowania.
    Przechodzi przez kolejne węzły (Nodes) decydując o kierunku przepływu na bazie stanu.
    """
    def __init__(self):
        self.nodes = {
            "extract_keywords": self._node_extract_keywords,
            "keyword_search": self._node_keyword_search,
            "text_fallback_search": self._node_text_fallback_search,
            "generate_response": self._node_generate_response
        }

    def execute(self, query: str) -> RAGState:
        """Uruchamia maszynę stanową dla danego zapytania."""
        state = RAGState(query)
        
        # Przepływ grafu stanów
        state = self.nodes["extract_keywords"](state)
        state = self.nodes["keyword_search"](state)
        
        # Bramka decyzyjna (Conditional Edge)
        if not state.retrieved_articles:
            state = self.nodes["text_fallback_search"](state)
            
        state = self.nodes["generate_response"](state)
        return state

    def _node_extract_keywords(self, state: RAGState) -> RAGState:
        """Węzeł 1: Ekstrahuje istotne słowa kluczowe z zapytania użytkownika."""
        # Czyszczenie znaków interpunkcyjnych i lowercase
        clean_query = re.sub(r'[^\w\s]', '', state.query.lower())
        words = clean_query.split()
        
        # Filtrujemy stop words i bierzemy słowa mające min. 3 litery (lub kluczowe skróty jak PM, EV)
        keywords = []
        for w in words:
            if w not in STOP_WORDS and (len(w) >= 3 or w in ["pm", "ev", "co2", "ast", "nfz"]):
                # Proste usuwanie końcówek fleksyjnych (lematyzacja uproszczona)
                stemmed = w
                if len(w) > 4:
                    # ucinamy polskie końcówki (np. -ami, -ach, -om, -owi, -em, -ego, -ych, -ie, -a, -y)
                    for suffix in ["ami", "ach", "ego", "ych", "owi", "em", "om", "ia", "ie", "y", "a"]:
                        if w.endswith(suffix):
                            stemmed = w[:-len(suffix)]
                            break
                keywords.append(stemmed)
        
        state.query_keywords = list(set(keywords))
        return state

    def _node_keyword_search(self, state: RAGState) -> RAGState:
        """Węzeł 2: Wyszukuje artykuły dopasowując słowa kluczowe zapytania do słów kluczowych artykułu."""
        if not state.query_keywords:
            return state

        articles = get_articles_from_db()
        matched = []
        
        for art in articles:
            # Pobieramy słowa kluczowe przypisane do artykułu
            art_keys = [k.lower() for k in art.get("keywords", [])]
            
            # Liczymy dopasowania
            score = 0
            for qk in state.query_keywords:
                for ak in art_keys:
                    if qk in ak or ak in qk:
                        score += 1
                        break
            
            if score > 0:
                matched.append((art, score))

        if matched:
            # Sortujemy po liczbie dopasowań (najwyższy score na początku)
            matched.sort(key=lambda x: x[1], reverse=True)
            state.retrieved_articles = [m[0] for m in matched[:2]]  # Top 2 artykuły
            state.retrieved_by = "keywords"
            state.sources = [m[0]["title"] for m in matched[:2]]
            
        return state

    def _node_text_fallback_search(self, state: RAGState) -> RAGState:
        """Węzeł 3 (Fallback): Wyszukuje słowa kluczowe w samej treści (Full-Text) artykułów."""
        if not state.query_keywords:
            return state

        articles = get_articles_from_db()
        matched = []

        for art in articles:
            content_lower = art.get("content", "").lower() + " " + art.get("summary", "").lower()
            
            score = 0
            for qk in state.query_keywords:
                # Szukamy słowa w tekście jako podciągu
                if qk in content_lower:
                    score += 1
            
            if score > 0:
                matched.append((art, score))

        if matched:
            matched.sort(key=lambda x: x[1], reverse=True)
            state.retrieved_articles = [m[0] for m in matched[:2]]
            state.retrieved_by = "text_fallback"
            state.sources = [m[0]["title"] for m in matched[:2]]

        return state

    def _node_generate_response(self, state: RAGState) -> RAGState:
        """Węzeł 4: Formułuje prompt i odpytuje LLM (Groq/OpenAI) na bazie pobranych artykułów."""
        context = ""
        if state.retrieved_articles:
            context_blocks = []
            for art in state.retrieved_articles:
                context_blocks.append(
                    f"ARTYKUŁ: {art['title']}\nKATEGORIA: {art['category']}\nTREŚĆ:\n{art['content']}"
                )
            context = "\n\n---\n\n".join(context_blocks)
        
        system_prompt = (
            "Jesteś życzliwym i profesjonalnym Eko-Asystentem Smog Atlas Małopolski.\n"
            "Odpowiadasz na zapytania użytkowników dotyczące smogu, ekologii, zdrowia i dotacji w Małopolsce.\n"
            "Używaj podanego kontekstu do sformułowania rzeczowej, prawdziwej odpowiedzi.\n"
            "Jeśli w kontekście nie ma odpowiedzi, odpowiedz na bazie swojej ogólnej wiedzy o ekologii, "
            "ale koniecznie zaznacz na początku, że nie znalazłeś bezpośrednich informacji w bazie wiedzy Smog Atlas."
        )

        user_prompt = f"ZAPYTANIE UŻYTKOWNIKA: {state.query}\n\n"
        if context:
            user_prompt += f"DOSTĘPNY KONTEKST Z BAZY WIEDZY:\n{context}\n\n"
        else:
            user_prompt += "BRAK BEZPOŚREDNIEGO KONTEKSTU W BAZIE WIEDZY.\n\n"
        
        user_prompt += "Odpowiedź sformułuj w czytelny sposób (użyj markdown, punktów). Odpowiadaj wyłącznie po polsku."

        # Wywołanie LLM z failoverem
        response_text = ""
        errors = []
        
        if settings.groq_api_key:
            try:
                response_text = _call_groq_sync(system_prompt, user_prompt)
            except Exception as e:
                errors.append(f"Groq API Error ({e})")
                
        if not response_text and settings.openai_api_key:
            try:
                response_text = _call_openai_sync(system_prompt, user_prompt)
            except Exception as e:
                errors.append(f"OpenAI API Error ({e})")
                
        if not response_text:
            if errors:
                response_text = f"Przepraszam, napotkałem problem podczas łączenia z modelami AI: {', '.join(errors)}"
            else:
                # Bardzo prosty fallback bez kluczy API
                if state.retrieved_articles:
                    art = state.retrieved_articles[0]
                    response_text = (
                        f"Znalazłem artykuł na ten temat: **{art['title']}**.\n\n"
                        f"Oto jego fragment:\n{art['summary']}\n\n"
                        f"Skonfiguruj klucz API (GROQ_API_KEY lub OPENAI_API_KEY) w pliku `.env`, "
                        f"aby otrzymywać pełne, spersonalizowane odpowiedzi generowane przez sztuczną inteligencję!"
                    )
                else:
                    response_text = (
                        "Niestety nie znalazłem w bazie wiedzy żadnego artykułu powiązanego z Twoim pytaniem.\n\n"
                        "Skonfiguruj klucz API (GROQ_API_KEY lub OPENAI_API_KEY) w pliku `.env`, "
                        "abym mógł odpowiedzieć na bazie mojej ogólnej wiedzy o środowisku!"
                    )

        state.response = response_text
        return state


def _call_groq_sync(system: str, user: str) -> str:
    import http.client
    import json
    
    conn = http.client.HTTPSConnection("api.groq.com")
    payload = json.dumps({
        "model": "llama-3.1-8b-instant",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ],
        "temperature": 0.5,
        "max_tokens": 1000
    })
    headers = {
        'Authorization': f'Bearer {settings.groq_api_key}',
        'Content-Type': 'application/json'
    }
    conn.request("POST", "/openai/v1/chat/completions", payload, headers)
    res = conn.getresponse()
    data = res.read()
    parsed = json.loads(data.decode("utf-8"))
    return parsed["choices"][0]["message"]["content"]


def _call_openai_sync(system: str, user: str) -> str:
    import http.client
    import json
    
    conn = http.client.HTTPSConnection("api.openai.com")
    payload = json.dumps({
        "model": "gpt-4o-mini",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user}
        ],
        "temperature": 0.5,
        "max_tokens": 1000
    })
    headers = {
        'Authorization': f'Bearer {settings.openai_api_key}',
        'Content-Type': 'application/json'
    }
    conn.request("POST", "/v1/chat/completions", payload, headers)
    res = conn.getresponse()
    data = res.read()
    parsed = json.loads(data.decode("utf-8"))
    return parsed["choices"][0]["message"]["content"]


# Prosty interfejs wywołania asystenta
def ask_rag_agent(query: str) -> dict:
    """Interfejs wejściowy do odpytania asystenta RAG."""
    graph = RAGStateGraph()
    state = graph.execute(query)
    return {
        "query": state.query,
        "response": state.response,
        "retrieved_by": state.retrieved_by,
        "sources": state.sources
    }
