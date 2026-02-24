import { useState } from 'react'
import './App.css'

const API_URL = import.meta.env.VITE_API_URL || ''

function App() {
  const [query, setQuery] = useState('')
  const [loading, setLoading] = useState(false)
  const [result, setResult] = useState(null)
  const [error, setError] = useState(null)

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!query.trim()) return

    setLoading(true)
    setError(null)
    setResult(null)

    try {
      const response = await fetch(`${API_URL}/search`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, limit: 5 }),
      })
      
      if (!response.ok) throw new Error('Search failed')
      
      const data = await response.json()
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <h1>arXiv RAG Search</h1>
      
      <form onSubmit={handleSearch} className="search-form">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask a question about arXiv papers..."
          className="search-input"
        />
        <button type="submit" disabled={loading} className="search-button">
          {loading ? 'Searching...' : 'Search'}
        </button>
      </form>

      {error && <div className="error">{error}</div>}

      {result && (
        <div className="results">
          <div className="answer">
            <h2>Answer</h2>
            <p>{result.answer}</p>
          </div>

          <div className="sources">
            <h2>Sources</h2>
            {result.sources.map((source, idx) => (
              <div key={idx} className="source-card">
                <h3>
                  <a href={source.url} target="_blank" rel="noopener noreferrer">
                    {source.id}
                  </a>
                </h3>
                <p className="title">{source.title}</p>
                <p className="authors">{source.authors}</p>
                <p className="categories">{source.categories}</p>
                <p className="abstract">{source.abstract}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default App
