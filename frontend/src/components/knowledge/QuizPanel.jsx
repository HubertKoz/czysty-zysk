import { useState } from 'react'
import { Check, X, Lightbulb, Coins, Trophy, ThumbsUp, BookOpen, ArrowLeft, ChevronLeft, ChevronRight } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import { submitQuiz } from '../../api/client.js'

const BORDER = 'rgba(255,255,255,0.08)'
const BLUE   = '#58a6ff'
const GREEN  = '#3fb950'
const RED    = '#f85149'
const YELLOW = '#e3b341'

export default function QuizPanel({ article, questions, onFinish }) {
  const [answers, setAnswers]     = useState({})
  const [submitted, setSubmitted] = useState(false)
  const [result, setResult]       = useState(null)
  const [loading, setLoading]     = useState(false)
  const [currentQ, setCurrentQ]   = useState(0)

  const allAnswered = questions.every((_, i) => answers[i] !== undefined)

  const handleSelect = (qIdx, optIdx) => {
    if (submitted) return
    setAnswers(prev => ({ ...prev, [qIdx]: optIdx }))
    if (qIdx === currentQ && currentQ < questions.length - 1) {
      setTimeout(() => setCurrentQ(qIdx + 1), 300)
    }
  }

  const handleSubmit = async () => {
    if (!allAnswered || loading) return
    setLoading(true)
    try {
      const ans = questions.map((_, i) => answers[i])
      const res = await submitQuiz(article.id, ans)
      setResult(res.data)
      setSubmitted(true)
    } catch (e) {
      console.error('Quiz submit error', e)
    } finally {
      setLoading(false)
    }
  }

  if (submitted && result) {
    const pct   = Math.round((result.correct / result.total) * 100)
    const ResultIcon = pct === 100 ? Trophy : pct >= 67 ? ThumbsUp : BookOpen
    const grade = pct === 100 ? 'Perfekcyjnie!' : pct >= 67 ? 'Nieźle!' : 'Spróbuj jeszcze raz'

    return (
      <div style={{ padding: 24, textAlign: 'center' }}>
        <ResultIcon size={48} color={pct === 100 ? YELLOW : pct >= 67 ? GREEN : '#8b949e'} style={{ margin: '0 auto 12px' }} />
        <div style={{ fontSize: 22, fontWeight: 700, color: '#e8eaf0', marginBottom: 6 }}>{grade}</div>
        <div style={{ fontSize: 15, color: '#8b949e', marginBottom: 16 }}>
          {result.correct}/{result.total} poprawnych odpowiedzi ({pct}%)
        </div>

        {result.coins_earned > 0 && (
          <div style={{
            display: 'inline-flex', alignItems: 'center', gap: 8,
            padding: '10px 20px', borderRadius: 20,
            background: `${YELLOW}15`, border: `1px solid ${YELLOW}44`,
            fontSize: 16, color: YELLOW, fontWeight: 700, marginBottom: 20,
          }}>
            <Coins size={18} /> +{result.coins_earned} Eko-Coinów!
          </div>
        )}

        <div style={{ textAlign: 'left', marginTop: 16, display: 'flex', flexDirection: 'column', gap: 12 }}>
          {result.results?.map((r, i) => (
            <div key={i} style={{
              background: 'rgba(22,27,34,0.95)', border: `1px solid ${r.correct ? GREEN + '44' : RED + '44'}`,
              borderRadius: 12, padding: '12px 16px',
            }}>
              <div style={{ fontSize: 13, color: '#c9d1d9', marginBottom: 6 }}>
                {i + 1}. {questions[i]?.question}
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 12, color: r.correct ? GREEN : RED }}>
                {r.correct ? <Check size={12} /> : <X size={12} />}
                {r.correct ? 'Poprawnie' : `Zła odpowiedź — poprawna: ${questions[i]?.options?.[r.correct_index]}`}
              </div>
              {r.explanation && (
                <div style={{ display: 'flex', alignItems: 'flex-start', gap: 4, fontSize: 12, color: '#8b949e', marginTop: 4 }}>
                  <Lightbulb size={11} style={{ flexShrink: 0, marginTop: 1 }} />
                  {r.explanation}
                </div>
              )}
            </div>
          ))}
        </div>

        <Button onClick={() => onFinish(result.coins_earned)} className="mt-6 gap-2">
          <ArrowLeft size={14} /> Wróć do Bazy Wiedzy
        </Button>
      </div>
    )
  }

  const q = questions[currentQ]
  if (!q) return null

  return (
    <div style={{ padding: 20 }}>
      <div style={{ display: 'flex', gap: 6, marginBottom: 20, justifyContent: 'center' }}>
        {questions.map((_, i) => (
          <div key={i} onClick={() => setCurrentQ(i)} style={{
            width: 28, height: 6, borderRadius: 3, cursor: 'pointer',
            background: i < currentQ ? GREEN : i === currentQ ? BLUE : BORDER,
            transition: 'background 0.3s',
          }} />
        ))}
      </div>

      <div style={{ fontSize: 11, color: '#484f58', marginBottom: 8 }}>
        PYTANIE {currentQ + 1} Z {questions.length}
      </div>
      <div style={{ fontSize: 16, fontWeight: 600, color: '#e8eaf0', marginBottom: 18, lineHeight: 1.5 }}>
        {q.question}
      </div>

      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {q.options?.map((opt, oi) => {
          const selected = answers[currentQ] === oi
          return (
            <button key={oi} onClick={() => handleSelect(currentQ, oi)} style={{
              padding: '12px 16px', borderRadius: 8, textAlign: 'left',
              fontSize: 14, cursor: 'pointer', fontFamily: 'inherit', lineHeight: 1.4,
              border: `1px solid ${selected ? BLUE : BORDER}`,
              background: selected ? `${BLUE}18` : 'transparent',
              color: selected ? BLUE : '#c9d1d9',
              transition: 'all 0.18s',
            }}>
              <span style={{
                display: 'inline-block', width: 22, height: 22, borderRadius: '50%',
                border: `1px solid ${selected ? BLUE : BORDER}`,
                background: selected ? BLUE : 'transparent',
                color: selected ? '#fff' : '#8b949e',
                fontSize: 11, fontWeight: 700,
                textAlign: 'center', lineHeight: '20px',
                marginRight: 10, flexShrink: 0,
              }}>
                {String.fromCharCode(65 + oi)}
              </span>
              {opt}
            </button>
          )
        })}
      </div>

      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 20, alignItems: 'center' }}>
        <Button variant="outline" size="sm" onClick={() => setCurrentQ(q => Math.max(0, q - 1))} disabled={currentQ === 0} className="gap-1">
          <ChevronLeft size={14} /> Wstecz
        </Button>

        {currentQ < questions.length - 1 ? (
          <Button variant="outline" size="sm" onClick={() => setCurrentQ(q => q + 1)} disabled={answers[currentQ] === undefined} className="gap-1">
            Dalej <ChevronRight size={14} />
          </Button>
        ) : (
          <Button onClick={handleSubmit} disabled={!allAnswered || loading} size="sm" className="gap-1.5">
            <Check size={14} />
            {loading ? 'Sprawdzam...' : 'Sprawdź odpowiedzi'}
          </Button>
        )}
      </div>
    </div>
  )
}
