"""
Moduł bazy wiedzy — artykuły ekologiczne + generowanie quizów przez LLM.
Artykuły hardkodowane (JSON) dla hackathonu. Quizy generowane przez Groq/OpenAI.
"""

import json
import httpx
from src.config import settings
from src.models.database import get_article_from_db

# ─── Artykuły ──────────────────────────────────────────────────────────────────

ARTICLES = [
    {
        "id": "pm25-vs-pm10",
        "title": "Czym różni się PM2.5 od PM10 i jak wnikają do płuc?",
        "category": "zdrowie",
        "difficulty": "sredni",
        "read_time": 4,
        "coins": 50,
        "summary": "Pył zawieszony to nie jeden rodzaj zanieczyszczenia. Poznaj różnicę między PM2.5 a PM10 i dowiedz się, dlaczego te mniejsze cząstki są groźniejsze.",
        "content": """## Czym jest pył zawieszony?

Pył zawieszony (ang. *Particulate Matter*, PM) to mieszanina mikroskopijnych cząstek stałych i kropelek cieczy zawieszonych w powietrzu. Dzielimy je według średnicy aerodynamicznej:

**PM10** — cząstki o średnicy poniżej 10 mikrometrów (µm). Dla porównania: ludzki włos ma ok. 70 µm grubości. PM10 zatrzymuje się głównie w górnych drogach oddechowych: nosie, gardle i tchawicy, wywołując kaszel, chrypkę i podrażnienia.

**PM2.5** — cząstki o średnicy poniżej 2,5 µm. To "mniejszy brat", pięciokrotnie drobniejszy niż PM10. Są na tyle małe, że swobodnie wnikają do oskrzeli, pęcherzyków płucnych, a nawet przenikają przez ścianki naczyń krwionośnych, trafiając bezpośrednio do krwiobiegu.

## Skąd się biorą?

Główne źródła PM2.5 w polskich miastach:
- **Piece węglowe i drewniane** (tzw. kopciuchy) — odpowiadają za 60-80% emisji w sezonie grzewczym
- **Ruch samochodowy** — spaliny i ścieranie opon/hamulców (emisja nie-spalinowa PM jest stała przez cały rok)
- **Przemysł** — głównie energetyka i metalurgia

## Normy i przekroczenia

| Norma | PM2.5 | PM10 |
|-------|-------|------|
| WHO (2021) | **5 µg/m³** rocznie | 15 µg/m³ rocznie |
| UE (2021) | 25 µg/m³ rocznie | 40 µg/m³ rocznie |
| Polska GIOŚ | 25 µg/m³ rocznie | 40 µg/m³ rocznie |

Nowy Sącz notuje zimowe dobowe wartości PM2.5 przekraczające **200 µg/m³** — czyli 40-krotność normy WHO.

## Ekwiwalent papierosowy

Badacze z Berkeley Earth obliczyli, że ekspozycja na **22 µg/m³ PM2.5 przez dobę** jest zdrowotnie równoważna wypaleniu jednego papierosa. Przy zimowym smogu w Nowym Sączu na poziomie 100 µg/m³ — to ponad 4 papierosy dziennie, nawet jeśli nigdy nie paliłeś.""",
    },
    {
        "id": "czyste-powietrze-2026",
        "title": "Program 'Czyste Powietrze' 2026 — jak zdobyć dotację na piec?",
        "category": "finanse",
        "difficulty": "latwy",
        "read_time": 6,
        "coins": 75,
        "summary": "Państwo dopłaca nawet 135 000 zł do wymiany pieca i termomodernizacji. Sprawdź, ile możesz dostać i jak złożyć wniosek.",
        "content": """## Program Czyste Powietrze — o co chodzi?

Program "Czyste Powietrze" to największy w historii Polski program dofinansowań do wymiany starych, wysokoemisyjnych kotłów i termomodernizacji budynków jednorodzinnych. Finansowany ze środków NFOŚiGW i funduszy unijnych.

## Trzy poziomy dofinansowania (2024–2026)

### Poziom Podstawowy
- **Dochód:** do 135 000 zł rocznie na osobę w rodzinie
- **Maksymalna dotacja:** do **66 000 zł** (zakup + montaż kotła + termomodernizacja)
- **Zaliczka:** 50% wartości dotacji przed realizacją

### Poziom Podwyższony
- **Dochód:** do 1 894 zł/miesiąc na osobę (lub 2 651 zł dla jednoosobowych)
- **Maksymalna dotacja:** do **99 000 zł**
- **Prefinansowanie:** możliwość wypłaty środków bezpośrednio do wykonawcy

### Poziom Najwyższy
- **Kryterium:** prawo do dodatku osłonowego lub węglowego
- **Maksymalna dotacja:** do **135 000 zł**
- **Termin rozliczenia:** 30 miesięcy od podpisania umowy

## Co można dofinansować?

✅ **Pompa ciepła** powietrzna lub gruntowa — pokrycie do 100% kosztów kwalifikowanych
✅ **Kocioł gazowy kondensacyjny** — do 30 000 zł
✅ **Podłączenie do sieci ciepłowniczej MPEC** — do 30 000 zł
✅ **Ocieplenie ścian, dachu, podłogi** — do 150 zł/m²
✅ **Wymiana okien i drzwi** — do 1 100 zł/okno
✅ **Panele fotowoltaiczne** (od 2024, łącznie z pompą ciepła)

## Jak złożyć wniosek?

1. **Wejdź na** gkd.gov.pl lub skontaktuj się z gminnym punktem konsultacyjnym
2. **Załóż konto** w systemie GWD (Generator Wniosków o Dofinansowanie)
3. **Wypełnij wniosek** — podaj dochód, adres, planowany zakres prac
4. **Podpisz elektronicznie** Profilem Zaufanym lub podpisem kwalifikowanym
5. **Czekaj na decyzję** — ok. 30 dni roboczych

## Ważne terminy Małopolski

W Małopolsce od 01.05.2024 obowiązuje całkowity zakaz eksploatacji kotłów bez klasy emisyjnej (tzw. kopciuchów). Wymiana do tego terminu = możliwe wnioskowanie o dotację z mocą wsteczną (30 dni).""",
    },
    {
        "id": "inwersja-termiczna",
        "title": "Dlaczego Nowy Sącz ma najgorszy smog w Europie? Inwersja termiczna",
        "category": "nauka",
        "difficulty": "sredni",
        "read_time": 5,
        "coins": 60,
        "summary": "Nowy Sącz to kotlina otoczona górami — geometria terenu i zjawisko inwersji termicznej sprawiają, że smog dosłownie nie ma dokąd uciec.",
        "content": """## Dlaczego kotliny są pułapką smogową?

Nowy Sącz leży w kotlinie sądeckiej — dolinie otoczonej górami Beskidu Sądeckiego i Małego. To idealna geograficzna pułapka dla zanieczyszczeń.

## Czym jest inwersja termiczna?

W normalnych warunkach temperatura spada wraz z wysokością (ok. 6°C/1000 m), a ciepłe powietrze przy ziemi unosi się do góry, mieszając atmosferę i rozpraszając zanieczyszczenia.

**Inwersja termiczna** — to odwrócenie tej zasady: przy gruncie jest chłodniej niż wyżej. Dzieje się tak gdy:
- Ziemia silnie oddaje ciepło w pogodną, bezwietrzną noc
- Przy ziemi tworzy się "czapa" zimnego, gęstego powietrza
- Cieplejsze powietrze powyżej działa jak pokrywka na garnku

Zanieczyszczenia emitowane przez piece i samochody **nie mogą uciec w górę** — pokrywka powietrzna je zatrzymuje. W kotlinie jak Nowy Sącz, otoczonej wzgórzami, nie mogą też odpłynąć na boki.

## Efekt kumulacji

```
   ⛰️⛰️⛰️⛰️⛰️⛰️⛰️⛰️
   ━━━━━━━━━━━━━━━━  ← warstwa cieplejszego powietrza (pokrywka)
   🏠💨🚗💨🏭💨🏠
   ━━━━━━━━━━━━━━━━  ← zimne powietrze przy gruncie
   🏠🏠🏠🏠🏠🏠🏠
```

Emisje z tysięcy pieców gromadzą się w coraz mniejszej warstwie. Przy wysokości mieszania 100 m (typowe dla silnej inwersji zimowej) — smog jest **10× bardziej stężony** niż przy typowych 1000 m.

## Dlaczego Nowy Sącz bije rekordy?

EEA (European Environment Agency) sklasyfikowała Nowy Sącz jako **drugie najbardziej zanieczyszczone miasto UE** pod względem PM10 (dane za 2023). Trzy czynniki łączą się tu wyjątkowo niekorzystnie:

1. **Geometria terenu** — głęboka kotlina, minimalne wentylowanie
2. **Emisja z ogrzewania** — wysoki % starych kotłów węglowych
3. **Klimat** — długie, mroźne zimy z częstymi ciszami atmosferycznymi

## Co pomaga?

- Wiatr (nawet słaby 3 m/s rozbija inwersję w kotlinach)
- Deszcz i śnieg (wymywają pył z atmosfery)
- Słońce (nagrzewa grunt → konwekcja → mieszanie)

Dlatego smog w Nowym Sączu jest **zima i w nocy** — latem i w wietrzne dni problemów praktycznie nie ma.""",
    },
    {
        "id": "mpec-vs-piec",
        "title": "MPEC czy własny piec? Porównanie kosztów i emisji",
        "category": "finanse",
        "difficulty": "latwy",
        "read_time": 5,
        "coins": 65,
        "summary": "Ile naprawdę kosztuje ogrzewanie węglowe vs sieć ciepłownicza MPEC? Porównujemy koszty i emisję PM2.5.",
        "content": """## Czy MPEC jest droższe niż węgiel?

To jeden z najczęstszych mitów. Przeanalizujmy rzeczywiste koszty dla mieszkania 70 m² w Nowym Sączu.

## Koszty ogrzewania — sezon grzewczy 2024/2025

| Źródło ciepła | Koszt sezonu | Emisja PM2.5 | Emisja CO₂ |
|--------------|-------------|--------------|-----------|
| Kocioł węglowy (stary) | 3 200–4 500 zł | ~5 400 mg/kWh | wysoka |
| Kocioł węglowy klasa 5 | 3 000–3 800 zł | ~450 mg/kWh | wysoka |
| Gaz ziemny | 4 200–5 500 zł | ~15 mg/kWh | średnia |
| **MPEC Nowy Sącz** | **3 600–4 200 zł** | **0 mg/kWh*** | niska |
| Pompa ciepła | 2 200–3 200 zł | 0 mg/kWh | niska |

*MPEC to ciepło sieciowe — emisja generowana centralnie (ciepłownia), poza obszarem mieszkalnym, z filtracją.

## Ukryte koszty kotła węglowego

Kocioł węglowy wymaga:
- **Składowania węgla** (ok. 3 tony na sezon) — potrzebujesz pomieszczenia
- **Regularnego palenia** — codziennie rano i wieczorem przez 6 miesięcy
- **Czyszczenia i serwisu** — ok. 300–500 zł rocznie
- **Wymiany kotła** co 15–20 lat — ok. 5 000–15 000 zł

## Co daje MPEC?

✅ Zero emisji PM2.5 z Twojego komina
✅ Zero obsługi — przekręcasz termostat i tyle
✅ Stała cena przez cały sezon (taryfa regulowana przez URE)
✅ Dostępne dofinansowanie z "Czystego Powietrza" do 30 000 zł na podłączenie

## Kiedy MPEC jest opłacalne?

Sieć ciepłownicza MPEC jest dostępna w centrum Nowego Sącza i wybranych dzielnicach. Opłaca się szczególnie gdy:
- Twój kocioł ma ponad 15 lat i wymaga wymiany
- Budujesz lub remontujesz — koszt podłączenia jest niższy niż nowego kotła
- Mieszkasz w kamienicy lub bloku z wieloma lokalami""",
    },
    {
        "id": "pompa-ciepla",
        "title": "Pompa ciepła — jak działa i czy opłaca się w Polsce?",
        "category": "technologie",
        "difficulty": "sredni",
        "read_time": 6,
        "coins": 70,
        "summary": "Pompy ciepła to przyszłość ogrzewania — zero emisji, niskie koszty eksploatacji, pełne dofinansowanie. Rozumiemy jak działają i kiedy się opłacają.",
        "content": """## Czym jest pompa ciepła?

Pompa ciepła to urządzenie, które pobiera ciepło z otoczenia (powietrza, gruntu lub wody) i przenosi je do instalacji grzewczej budynku. Działa jak lodówka, ale odwrotnie.

## Jak działa? (w 3 krokach)

1. **Parownik** — czynnik chłodniczy pochłania ciepło z zewnętrznego powietrza (nawet przy -20°C)
2. **Sprężarka** — sprężenie czynnika podnosi jego temperaturę (jak pompa rowerowa nagrzewa się przy pompowaniu)
3. **Skraplacz** — ciepło przekazywane do wody grzewczej lub podłogówki

## Współczynnik efektywności COP

Kluczowy parametr pompy ciepła to **COP (Coefficient of Performance)**:

$$COP = \frac{\text{energia cieplna [kWh]}}{\text{energia elektryczna [kWh]}}$$

Typowe wartości:
- **COP = 3** → 1 kWh prądu daje 3 kWh ciepła (300% sprawność)
- **COP = 4–5** → nowoczesne pompy powietrzne przy temp. -5°C

Dla porównania: kocioł gazowy kondensacyjny ma max sprawność 109%.

## Koszty i opłacalność w Polsce (2025)

Przy cenie prądu **0,70 zł/kWh** i COP = 3.5:
- Koszt ciepła: 0,70 / 3,5 = **0,20 zł/kWh**
- Kocioł gazowy (0,35 zł/kWh gazu, η=0.9): ~0,39 zł/kWh

Pompa ciepła jest **2× tańsza w eksploatacji** od gazu.

## Kiedy pompa ciepła NIE jest dobrym wyborem?

❌ Stary budynek bez izolacji (wysokie zapotrzebowanie na ciepło)
❌ Grzejniki zamiast podłogówki (pompa potrzebuje niskiej temperatury zasilania)
❌ Mała działka bez możliwości montażu jednostki zewnętrznej

## Dofinansowanie 2024–2026

W programie "Czyste Powietrze":
- Pompa powietrzna: do **37 000 zł** dotacji
- Pompa gruntowa: do **45 000 zł** dotacji
- Dodatkowe 5 000 zł przy wykonaniu audytu energetycznego""",
    }
]

ARTICLES_INDEX = {a["id"]: a for a in ARTICLES}

# ─── Generowanie quizu przez LLM ───────────────────────────────────────────────

QUIZ_SYSTEM_PROMPT = """Jesteś ekspertem od jakości powietrza i ekologii w Polsce.
Generujesz quiz sprawdzający wiedzę po przeczytaniu artykułu.
Odpowiadaj WYŁĄCZNIE w formacie JSON, bez żadnego dodatkowego tekstu."""

QUIZ_USER_TEMPLATE = """Na podstawie poniższego artykułu wygeneruj dokładnie 3 pytania quizowe.

ARTYKUŁ:
{content}

Format odpowiedzi (JSON):
{{
  "questions": [
    {{
      "question": "Treść pytania?",
      "options": ["Odpowiedź A", "Odpowiedź B", "Odpowiedź C", "Odpowiedź D"],
      "correct": 0,
      "explanation": "Krótkie wyjaśnienie dlaczego ta odpowiedź jest poprawna."
    }}
  ]
}}

Zasady:
- Pytania po polsku
- Jedna poprawna odpowiedź (indeks 0-3 w polu "correct")
- Pytania muszą testować rozumienie, nie tylko pamiętanie
- Odpowiedzi wiarygodne (żadnych absurdów)"""


async def generate_quiz_llm(article_id: str) -> list[dict]:
    """Generuje quiz dla artykułu przez Groq (szybki, darmowy) lub OpenAI."""
    article = get_article_from_db(article_id)
    if not article:
        return []

    if settings.groq_api_key:
        try:
            return await _call_groq(article)
        except Exception:
            pass

    if settings.openai_api_key:
        try:
            return await _call_openai(article)
        except Exception:
            pass

    return []


async def _call_groq(article: dict) -> list[dict]:
    prompt = QUIZ_USER_TEMPLATE.format(content=article["content"][:3000])
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.groq_api_key}"},
            json={
                "model": "llama-3.1-8b-instant",
                "messages": [
                    {"role": "system", "content": QUIZ_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.3,
                "max_tokens": 800,
                "response_format": {"type": "json_object"},
            },
        )
        data = r.json()
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return parsed.get("questions", [])


async def _call_openai(article: dict) -> list[dict]:
    prompt = QUIZ_USER_TEMPLATE.format(content=article["content"][:3000])
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={
                "model": "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content": QUIZ_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.3,
                "response_format": {"type": "json_object"},
            },
        )
        data = r.json()
        content = data["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        return parsed.get("questions", [])
