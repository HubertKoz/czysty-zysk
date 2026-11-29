import { createContext, useContext, useState, useEffect } from 'react'
import { SESSION_ID } from '../App.jsx'
import {
  getKnowledgeArticles,
  getKnowledgeArticle,
  getKnowledgeCategories,
  getQuiz,
  addCoins,
} from '../api/client.js'
import { useProfileContext } from './ProfileContext.jsx'

const KnowledgeContext = createContext(null)

function asArray(value) {
  return Array.isArray(value) ? value : []
}

export function KnowledgeProvider({ children }) {
  const { reload: reloadProfile } = useProfileContext()

  const [articles, setArticles]       = useState([])
  const [categories, setCategories]   = useState([])
  const [selectedCat, setSelectedCat] = useState('all')
  const [search, setSearch]           = useState('')
  const [loading, setLoading]         = useState(true)

  const [view, setView]                   = useState('list') // 'list' | 'article' | 'quiz'
  const [activeArticle, setActiveArticle] = useState(null)
  const [fullArticle, setFullArticle]     = useState(null)
  const [quizQuestions, setQuizQuestions] = useState([])
  const [quizLoading, setQuizLoading]     = useState(false)
  const [completed, setCompleted]         = useState(new Set())

  const loadArticlesAndCategories = async () => {
    setLoading(true)
    try {
      const [arts, cats] = await Promise.all([
        getKnowledgeArticles(),
        getKnowledgeCategories(),
      ])
      const articlesData = asArray(arts.data)
      const categoriesData = asArray(cats.data)
      setArticles(articlesData)
      setCategories([{ id: 'all', label: 'Wszystkie' }, ...categoriesData])
    } catch (e) {
      console.error('Failed to load articles/categories', e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadArticlesAndCategories()
  }, [])

  const filtered = articles.filter(a => {
    const matchCat    = selectedCat === 'all' || a.category === selectedCat
    const matchSearch = !search
      || a.title.toLowerCase().includes(search.toLowerCase())
      || a.summary?.toLowerCase().includes(search.toLowerCase())
    return matchCat && matchSearch
  })

  const openArticle = async (article) => {
    setActiveArticle(article)
    setView('article')
    try {
      const res = await getKnowledgeArticle(article.id)
      setFullArticle(res.data)
    } catch {
      setFullArticle(article)
    }
  }

  const startQuiz = async () => {
    if (!activeArticle) return
    setQuizLoading(true)
    setView('quiz')
    try {
      const res = await getQuiz(activeArticle.id)
      setQuizQuestions(res.data?.questions ?? [])
    } catch (e) {
      console.error('Failed to load quiz', e)
    } finally {
      setQuizLoading(false)
    }
  }

  const backToList = () => {
    setView('list')
    setActiveArticle(null)
    setFullArticle(null)
    setQuizQuestions([])
  }

  const onQuizFinish = async (articleId, coinsEarned) => {
    if (coinsEarned > 0) {
      try {
        await addCoins(SESSION_ID, {
          coins: coinsEarned,
          reason: `Quiz: ${activeArticle?.title}`,
          article_id: articleId,
        })
        // Odśwież profil globalnie, aby natychmiast zaktualizować stan monet i osiągnięć!
        await reloadProfile()
      } catch (e) {
        console.error('addCoins error', e)
      }
    }
    setCompleted(prev => new Set([...prev, articleId]))
    backToList()
  }

  const value = {
    articles,
    categories,
    filtered,
    selectedCat,
    setSelectedCat,
    search,
    setSearch,
    loading,
    view,
    setView,
    activeArticle,
    fullArticle,
    quizQuestions,
    quizLoading,
    completed,
    openArticle,
    startQuiz,
    backToList,
    onQuizFinish,
  }

  return (
    <KnowledgeContext.Provider value={value}>
      {children}
    </KnowledgeContext.Provider>
  )
}

export function useKnowledgeContext() {
  const context = useContext(KnowledgeContext)
  if (!context) {
    throw new Error('useKnowledgeContext must be used within a KnowledgeProvider')
  }
  return context;
}
