---
name: project-frontend-refactor
description: Frontend SmogAtlas — architektura po refaktorze (shadcn + lucide + hooks + komponenty)
metadata:
  type: project
---

Frontend SmogAtlas (Vite + React JSX) przeszedł pełny refaktor zgodnie z zasadami: oddzielne komponenty, hooki dla logiki, shadcn/ui, lucide-react zamiast emoji.

**Why:** Hackathon AGH II sem, projekt SmogAtlas monitorowania jakości powietrza w Nowym Sączu. Refaktor poprawia czytelność i jakość kodu.

**How to apply:** Przy dodawaniu nowych funkcjonalności trzymaj się tej struktury:
- Nowy widok/sekcja → komponent w odpowiednim podfolderze (`home/`, `knowledge/`, `profile/`)
- Logika API + stan → hook w `src/hooks/`
- Ikony → lucide-react (NIE emoji)
- Przyciski/inputy/dialogi/taby → shadcn (`src/components/ui/`) – nie modyfikować plików ui/, customizować przez className/style przy użyciu

**Struktura po refaktorze:**
- `src/lib/utils.js` – cn()
- `src/lib/pm25.js` – pm25Color, pm25Label, getSectionBg
- `src/hooks/useAirQuality.js` – dane PM2.5/pogoda/czujniki
- `src/hooks/useKnowledge.js` – artykuły/quiz/kategorie
- `src/hooks/useProfile.js` – profil/ranking/osiągnięcia
- `src/components/ui/` – shadcn: Button, Badge, Input, Card, Dialog, Tabs, Progress, Slider, Select, Separator
- `src/components/home/` – ForecastStrip, WeatherRow, CigaretteWidget, HealthVisualization, TimeMachinePanel, SandboxPanel, CommunityImpactBoard, AnalyticsSidebar
- `src/components/knowledge/` – DiffBadge, CategoryPill, ArticleCard, ArticleReader, QuizPanel
- `src/components/profile/` – EkoGarden (+ TREE_STAGES export), AchievementCard, Leaderboard, CommunityImpact, EditProfileModal

**Shadcn CSS dark theme:** zmienne w `src/index.css`, importowany w `main.jsx`. Tailwind v3 + postcss.config.cjs + tailwind.config.cjs. Path alias `@` → `src/`.
