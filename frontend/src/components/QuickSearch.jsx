
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api'

export default function QuickSearch() {
  const [query, setQuery] = useState('')
  const [searchBy, setSearchBy] = useState('issue')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const navigate = useNavigate()

  async function handleSearch(e) {
    e.preventDefault()

    if (!query.trim()) {
      setError('Please enter something to search.')
      return
    }

    setLoading(true)
    setError('')
    setResults([])

    try {
      const response = await api.get('/search/quick/', {
        params: {
          q: query.trim(),
          by: searchBy
        }
      })

      const data = response.data
      setResults(Array.isArray(data) ? data : data.results || [])
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Search failed. Please check your connection or try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="card quick">
      <h3>Find Previous Projects</h3>

      <p className="muted">
        Search previous student projects before submitting your own.
      </p>

      <form onSubmit={handleSearch}>
        <div className="chips">
          <button
            type="button"
            className={`chip ${searchBy === 'issue' ? 'active' : ''}`}
            onClick={() => setSearchBy('issue')}
          >
            Issue
          </button>

          <button
            type="button"
            className={`chip ${searchBy === 'technology' ? 'active' : ''}`}
            onClick={() => setSearchBy('technology')}
          >
            Technology
          </button>

          <button
            type="button"
            className={`chip ${searchBy === 'course' ? 'active' : ''}`}
            onClick={() => setSearchBy('course')}
          >
            Course
          </button>
        </div>

        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search previous projects..."
        />

        <button type="submit" disabled={loading}>
          {loading ? 'Searching...' : 'Search Projects'}
        </button>
      </form>

      {error && <p className="error">{error}</p>}

      {results.length > 0 && (
        <ul className="results">
          {results.map((project, index) => (
            <li key={project.id || index}>
              <strong>{project.title}</strong>
              <p className="muted">
                {project.abstract || project.description || ''}
              </p>
            </li>
          ))}
        </ul>
      )}

      {!loading && !error && query && results.length === 0 && (
        <p className="muted">No matching projects found.</p>
      )}
    </div>
  )
}
