# SmogAtlas — Instrukcja uruchomienia

## Struktura projektu

```
smog-atlas/
├── backend/
│   ├── main.py                     ← FastAPI app
│   ├── requirements.txt
│   ├── .env.example                ← skopiuj jako .env
│   └── src/
│       ├── config.py               ← ustawienia (czytane z .env)
│       ├── models/
│       │   ├── data_fetcher.py     ← GIOŚ, Open-Meteo, Airly
│       │   ├── chronos_model.py    ← prognozowanie PM2.5 (Chronos lub sklearn)
│       │   ├── causal_model.py     ← PCMCI+ analiza przyczynowa
│       │   └── gaussian_plume.py   ← model dyspersji Gaussa (what-if)
│       └── routes/
│           ├── forecast.py         ← /api/forecast/*
│           ├── causal.py           ← /api/causal/*
│           ├── whatif.py           ← /api/whatif/*
│           └── location.py         ← /api/location/*
└── frontend/
    ├── package.json
    ├── vite.config.js              ← proxy /api → backend port 8000
    └── src/
        ├── App.jsx                 ← routing (3 strony)
        ├── api/client.js           ← axios do backendu
        ├── pages/
        │   ├── MapPage.jsx         ← strona 1: mapa z warstwami
        │   ├── WhatIfPage.jsx      ← strona 2: scenariusze + historia
        │   └── LocationPage.jsx    ← strona 3: lokalizacja + forecast
        └── components/
            ├── AQIGauge.jsx        ← kółkowy wskaźnik PM2.5
            └── ForecastChart.jsx   ← wykres prognozy (recharts)
```

---

## 1. Backend

### Wymagania
- Python 3.11+

### Instalacja

```bash
cd smog-atlas/backend

# Skopiuj konfigurację
# cp .env.example .env

# Zainstaluj zależności
pip install -r requirements.txt

# Opcjonalnie (duże, ale dają lepsze modele):
pip install tigramite                # PCMCI+ kauzalna analiza
pip install chronos-forecasting torch  # foundation model (wymaga ~2GB)
```

### Uruchomienie

```bash
uvicorn main:app --reload --port 8000
```

Dokumentacja API: http://localhost:8000/docs

---

## 2. Frontend

### Wymagania
- Node.js 18+ i npm

### Instalacja i uruchomienie

```bash
cd smog-atlas/frontend
npm install
npm run dev
```

Aplikacja: http://localhost:5173

Vite automatycznie przekierowuje `/api/*` → `http://localhost:8000` (konfiguracja w `vite.config.js`).

---

## 3. Klucze API — co podłączyć i jak

### A) GIOŚ API — **bez klucza, działa od razu**
Oficjalne API Głównego Inspektoratu Ochrony Środowiska.
- Stacja Nowy Sącz: ID 426, ul. Nadbrzeżna
- Dane: PM2.5, PM10, NO2, SO2, CO, O3, C6H6 — co godzinę
- Historia: ostatnie ~30 dni
- Docs: https://powietrze.gios.gov.pl/pjp/content/api

### B) Open-Meteo — **bez klucza, działa od razu**
Prognoza CAMS (Copernicus) i historia ERA5.
- Używane do: prognoza PM2.5/PM10/NO2 na 5 dni + dane pogodowe do modeli
- Docs: https://open-meteo.com/en/docs/air-quality-api

### C) Airly API — **darmowe dla edu/hackathon**
Gęsta sieć czujników, rozdzielczość ulicy.

```
1. Idź na: https://developer.airly.org/
2. Zarejestruj się jako "Education / Research"
3. Dostaniesz klucz API emailem (zwykle w ciągu godziny)
4. Wpisz do backend/.env:
   AIRLY_API_KEY=twoj_klucz_tutaj
```

### D) AQICN Token — **darmowe**
Globalny agregator AQI.

```
1. Idź na: https://aqicn.org/data-platform/token/
2. Podaj email → token przyjdzie od razu
3. Wpisz do backend/.env:
   AQICN_TOKEN=twoj_token_tutaj
```

### E) Modele AI — opcjonalne

**Groq (darmowe, Llama 3 — do nudges):**
```
1. https://console.groq.com/ → Log in with GitHub
2. API Keys → Create API Key
3. Wpisz do .env: GROQ_API_KEY=...
```

**OpenAI (płatne, GPT-4o-mini):**
```
1. https://platform.openai.com/api-keys
2. Wpisz do .env: OPENAI_API_KEY=...
```

---

## 4. Modele AI — co się dzieje bez kluczy

| Model | Dostępny bez klucza? | Fallback |
|-------|---------------------|----------|
| GIOŚ API | ✅ Tak | — |
| Open-Meteo CAMS | ✅ Tak | — |
| Chronos (forecasting) | Wymaga `pip install` | ExtraTreesRegressor |
| PCMCI+ (causal) | Wymaga `pip install tigramite` | Korelacja Pearsona |
| Gaussian plume (what-if) | ✅ Tak (czysty Python) | — |
| Airly | Wymaga klucza | Brak danych przestrzennych |

Aplikacja działa w pełni bez żadnych kluczy — dane GIOŚ + Open-Meteo wystarczą do demonstracji wszystkich 3 stron.

---

## 5. Szybki test backendu

```bash
# Sprawdź czy backend żyje
curl http://localhost:8000/api/health

# Pobierz prognozę PM2.5
curl "http://localhost:8000/api/forecast/pm25?horizon=24"

# Pobierz dzielnice do what-if
curl http://localhost:8000/api/whatif/districts

# Symuluj przejście 30% Kaduku na MPEC
curl -X POST http://localhost:8000/api/whatif/simulate \
  -H "Content-Type: application/json" \
  -d '{"changes": {"kaduk": 0.3}, "wind_speed": 2.0, "wind_direction": 270}'
```
