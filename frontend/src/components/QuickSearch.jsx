
import { useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api'

export default function QuickSearch() {
  const [query, setQuery] = useState('')
  const [searchBy, setSearchBy] = useState('issue')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [searchedQuery, setSearchedQuery] = useState('')

  async function handleSearch(e) {
    e.preventDefault()

    if (!query.trim()) {
      setError('Please enter something to search.')
      return
    }
    if (query.trim().length < 2) {
      setError('Enter at least 2 characters to search.')
      return
    }

    setLoading(true)
    setError('')
    setResults([])
    setSearchedQuery(query.trim())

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
            className={`chip ${searchBy === 'programme' ? 'active' : ''}`}
            onClick={() => setSearchBy('programme')}
          >
            Programme
          </button>
        </div>

        <input
          aria-label="Search previous projects"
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
          {results.map((project) => (
            <li key={project.project_id}>
              <strong>
                <Link to={`/projects/${project.project_id}`}>{project.title}</Link>
              </strong>
              <p className="muted">
                  {[project.area, project.academic_year, project.programme]
                    .filter(Boolean).join(' · ')}
              </p>
              {project.technologies?.length > 0 && (
                <p className="muted">{project.technologies.join(' · ')}</p>
              )}
            </li>
          ))}
        </ul>
      )}

      {!loading && !error && searchedQuery === query.trim() && results.length === 0 && (
        <p className="muted">No matching projects found.</p>
      )}
    </div>
  )
}
