import { useState, useEffect, useRef } from 'react'
import { ArrowLeft, Clock, Coins, Check } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Progress } from '@/components/ui/progress'
import DiffBadge from './DiffBadge.jsx'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import './ArticleMarkdown.css'

const BORDER = 'rgba(255,255,255,0.08)'

/**
 * Własne renderery Markdown — dopasowane do ciemnego motywu aplikacji.
 * Każdy element dostaje klasę z zakresu .md-body lub własny styl inline.
 */
const MD_COMPONENTS = {
  // Nagłówki z anchor-id (dla linków wewnętrznych)
  h1: ({ children, id }) => <h1 id={id}>{children}</h1>,
  h2: ({ children, id }) => <h2 id={id}>{children}</h2>,
  h3: ({ children, id }) => <h3 id={id}>{children}</h3>,
  h4: ({ children, id }) => <h4 id={id}>{children}</h4>,

  // Tabele GFM
  table: ({ children }) => (
    <div style={{ overflowX: 'auto', margin: '1em 0' }}>
      <table>{children}</table>
    </div>
  ),

  // Obrazki ze stylem
  img: ({ src, alt }) => (
    <img
      src={src}
      alt={alt || ''}
      loading="lazy"
      style={{ maxWidth: '100%', borderRadius: 8, border: `1px solid ${BORDER}`, marginTop: 8 }}
    />
  ),

  // Linki otwierają się w nowej karcie
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noopener noreferrer">{children}</a>
  ),

  // Bloki kodu z etykietą języka
  pre: ({ children }) => <pre>{children}</pre>,

  code: ({ className, children, inline }) => {
    const lang = (className ?? '').replace('language-', '')
    if (inline) {
      return <code>{children}</code>
    }
    return (
      <div style={{ position: 'relative' }}>
        {lang && (
          <span style={{
            position: 'absolute', top: 8, right: 12,
            fontSize: 10, color: '#484f58', fontFamily: 'monospace', userSelect: 'none',
          }}>{lang}</span>
        )}
        <code className={className}>{children}</code>
      </div>
    )
  },
}

export default function ArticleReader({ article, onBack, onStartQuiz, completed }) {
  const [progress, setProgress] = useState(0)
  const bodyRef = useRef(null)

  useEffect(() => {
    setProgress(0)
    if (bodyRef.current) bodyRef.current.scrollTop = 0
  }, [article?.id])

  useEffect(() => {
    const el = bodyRef.current
    if (!el) return
    const onScroll = () => {
      const max = el.scrollHeight - el.clientHeight
      const pct = max > 0 ? (el.scrollTop / max) * 100 : 100
      setProgress(Math.min(100, Math.round(pct)))
    }
    el.addEventListener('scroll', onScroll)
    return () => el.removeEventListener('scroll', onScroll)
  }, [])

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      {/* ── Nagłówek ─────────────────────────────────────────────────────── */}
      <div style={{ padding: '16px 20px', borderBottom: `1px solid ${BORDER}`, flexShrink: 0 }}>
        <Button
          variant="ghost" size="sm" onClick={onBack}
          className="mb-2 gap-1.5 text-muted-foreground px-0 hover:bg-transparent"
        >
          <ArrowLeft size={14} /> Wróć do listy
        </Button>

        <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 8 }}>
          <DiffBadge difficulty={article.difficulty} />
          <span style={{ display: 'flex', alignItems: 'center', gap: 3, fontSize: 12, color: '#484f58' }}>
            <Clock size={11} /> {article.read_time} min
          </span>
          <span style={{ display: 'flex', alignItems: 'center', gap: 3, fontSize: 12, color: '#e3b341' }}>
            <Coins size={11} /> {article.coins} po ukończeniu
          </span>
        </div>

        <h2 style={{ margin: 0, fontSize: 20, fontWeight: 700, color: '#e8eaf0' }}>
          {article.title}
        </h2>

        <div style={{ marginTop: 10 }}>
          <Progress value={progress} className="h-1" />
          <span style={{ fontSize: 11, color: '#484f58', marginTop: 3, display: 'block' }}>
            Postęp czytania: {progress}%
          </span>
        </div>
      </div>

      {/* ── Treść Markdown ────────────────────────────────────────────────── */}
      <div ref={bodyRef} style={{ flex: 1, overflowY: 'auto', padding: '20px 24px' }}>
        <article className="md-body">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={MD_COMPONENTS}
          >
            {article.content ?? ''}
          </ReactMarkdown>
        </article>
      </div>

      {/* ── Stopka z przyciskiem quizu ────────────────────────────────────── */}
      <div style={{
        padding: '16px 20px', borderTop: `1px solid ${BORDER}`,
        flexShrink: 0, display: 'flex', justifyContent: 'center',
      }}>
        {completed ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#3fb950', fontSize: 14 }}>
            <Check size={16} /> Artykuł ukończony — punkty już przyznane
          </div>
        ) : (
          <Button onClick={onStartQuiz} className="gap-2">
            <Coins size={14} />
            Rozwiąż Quiz — Zdobądź {article.coins} monet
          </Button>
        )}
      </div>
    </div>
  )
}
