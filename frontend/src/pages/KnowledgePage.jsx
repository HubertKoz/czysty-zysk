import { BookOpen, FileText, CheckCircle, Coins, Bot } from 'lucide-react'
import { Input } from '@/components/ui/input'
import { Card, CardContent } from '@/components/ui/card'
import { Separator } from '@/components/ui/separator'
import { Button } from '@/components/ui/button'
import { ArrowLeft } from 'lucide-react'
import CategoryPill from '../components/knowledge/CategoryPill.jsx'
import ArticleCard from '../components/knowledge/ArticleCard.jsx'
import ArticleReader from '../components/knowledge/ArticleReader.jsx'
import QuizPanel from '../components/knowledge/QuizPanel.jsx'
import { useKnowledge } from '../hooks/useKnowledge.js'

const BORDER = 'rgba(255,255,255,0.08)'

const STATS_DEF = [
  { key: 'articles',   label: 'Artykuły',  Icon: FileText      },
  { key: 'completed',  label: 'Ukończone', Icon: CheckCircle   },
  { key: 'available',  label: 'Do zdobycia', Icon: Coins       },
]

export default function KnowledgePage() {
  const {
    articles, categories, filtered,
    selectedCat, setSelectedCat,
    search, setSearch,
    loading,
    view, setView,
    activeArticle, fullArticle,
    quizQuestions, quizLoading,
    completed,
    openArticle, startQuiz, backToList, onQuizFinish,
  } = useKnowledge()

  const statsData = {
    articles:  articles.length,
    completed: completed.size,
    available: articles.filter(a => !completed.has(a.id)).reduce((s, a) => s + (a.coins ?? 0), 0) + ' monet',
  }

  return (
    <div style={{ maxWidth: 900, margin: '0 auto', padding: '24px 16px', minHeight: '100vh' }}>

      {view === 'article' && (
        <Card className="min-h-[600px] flex flex-col" style={{ minHeight: 600, display: 'flex', flexDirection: 'column' }}>
          {fullArticle ? (
            <ArticleReader
              article={fullArticle}
              onBack={backToList}
              onStartQuiz={startQuiz}
              completed={completed.has(fullArticle.id)}
            />
          ) : (
            <div style={{ padding: 40, textAlign: 'center', color: '#8b949e' }}>Ładowanie...</div>
          )}
        </Card>
      )}

      {view === 'quiz' && (
        <Card>
          <div style={{ padding: '16px 20px', borderBottom: `1px solid ${BORDER}` }}>
            <Button variant="ghost" size="sm" onClick={() => setView('article')} className="gap-1.5 px-0 text-muted-foreground hover:bg-transparent mb-1">
              <ArrowLeft size={14} /> Wróć do artykułu
            </Button>
            <h2 style={{ margin: '6px 0 0', fontSize: 17, color: '#e8eaf0' }}>
              Quiz: {activeArticle?.title}
            </h2>
          </div>
          {quizLoading ? (
            <div style={{ padding: 40, textAlign: 'center', color: '#8b949e' }}>
              <Bot size={24} style={{ margin: '0 auto 12px' }} />
              Generuję pytania AI...
            </div>
          ) : (
            <QuizPanel
              article={activeArticle}
              questions={quizQuestions}
              onFinish={(coinsEarned) => onQuizFinish(activeArticle?.id, coinsEarned)}
            />
          )}
        </Card>
      )}

      {view === 'list' && (
        <>
          <div style={{ marginBottom: 24 }}>
            <h1 style={{ margin: '0 0 6px', fontSize: 24, fontWeight: 700, color: '#e8eaf0', display: 'flex', alignItems: 'center', gap: 8 }}>
              <BookOpen size={24} /> Baza Wiedzy
            </h1>
            <p style={{ margin: 0, color: '#8b949e', fontSize: 14 }}>
              Naucz się o jakości powietrza, zdobywaj Eko-Coiny i poprawiaj swój Profil.
            </p>
          </div>

          <div style={{ display: 'flex', gap: 10, marginBottom: 16, flexWrap: 'wrap', alignItems: 'center' }}>
            <Input
              value={search}
              onChange={e => setSearch(e.target.value)}
              placeholder="Szukaj artykułów..."
              className="flex-1 min-w-[200px]"
            />
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {categories.map(cat => (
                <CategoryPill
                  key={cat.id}
                  label={cat.label}
                  active={selectedCat === cat.id}
                  onClick={() => setSelectedCat(cat.id)}
                />
              ))}
            </div>
          </div>

          <div style={{ display: 'flex', gap: 12, marginBottom: 20, flexWrap: 'wrap' }}>
            {STATS_DEF.map(({ key, label, Icon }) => (
              <Card key={key} className="flex-1 min-w-[100px]">
                <CardContent className="p-3 flex items-center gap-3">
                  <Icon size={18} color="#58a6ff" />
                  <div>
                    <div style={{ fontSize: 16, fontWeight: 700, color: '#e8eaf0' }}>{statsData[key]}</div>
                    <div style={{ fontSize: 11, color: '#484f58' }}>{label}</div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {loading ? (
            <div style={{ textAlign: 'center', padding: 48, color: '#8b949e' }}>Ładowanie artykułów...</div>
          ) : filtered.length === 0 ? (
            <div style={{ textAlign: 'center', padding: 48, color: '#8b949e' }}>
              Brak artykułów dla tej kategorii / frazy.
            </div>
          ) : (
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 14 }}>
              {filtered.map(a => (
                <ArticleCard
                  key={a.id}
                  article={a}
                  completed={completed.has(a.id)}
                  onClick={() => openArticle(a)}
                />
              ))}
            </div>
          )}
        </>
      )}
    </div>
  )
}
