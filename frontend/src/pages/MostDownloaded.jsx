import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api, { errorLines } from '../api'

export default function MostDownloaded() {
  const [by, setBy] = useState('project')
  const [action, setAction] = useState('')
  const [days, setDays] = useState('0')
  const [limit, setLimit] = useState('10')
  const [rows, setRows] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    setLoading(true)
    setError('')
    api.get('/reports/most-accessed/', { params: { by, action, days, limit } })
      .then((r) => setRows(r.data.results))
      .catch((err) => setError(errorLines(err).join(' ')))
      .finally(() => setLoading(false))
  }, [by, action, days, limit])

  const max = rows.length ? Math.max(...rows.map((r) => r.total)) : 1

  return (
    <div>
      <h2 className="page-title">Most viewed and downloaded</h2>
      <div className="card">
        <div className="filters">
          <select value={by} onChange={(e) => setBy(e.target.value)}>
            <option value="project">Projects</option>
            <option value="document">Documents</option>
          </select>
          <select value={action} onChange={(e) => setAction(e.target.value)}>
            <option value="">Views and downloads</option>
            <option value="VIEW">Views only</option>
            <option value="DOWNLOAD">Downloads only</option>
          </select>
          <select value={days} onChange={(e) => setDays(e.target.value)}>
            <option value="0">All time</option>
            <option value="7">Last 7 days</option>
            <option value="30">Last 30 days</option>
            <option value="365">Last year</option>
          </select>
          <select value={limit} onChange={(e) => setLimit(e.target.value)}>
            <option value="5">Top 5</option>
            <option value="10">Top 10</option>
            <option value="20">Top 20</option>
          </select>
        </div>

        {error && <p className="error">{error}</p>}
        {loading && <p className="muted">Loading...</p>}
        {!loading && !error && rows.length === 0 && <p className="muted">Nothing viewed or downloaded yet.</p>}

        <ol className="bars">
          {rows.map((r) => (
            <li key={by === 'document' ? r.document_id : r.project_id}>
              <div className="bar-head">
                <Link to={`/projects/${r.project_id}`}>{r.title}</Link>
                {by === 'document' && <span className="muted"> in {r.project_title}</span>}
                {by === 'project' && <span className="muted"> {r.documents} document(s)</span>}
                <b>{r.total}</b>
              </div>
              <div className="bar"><div style={{ width: `${(r.total / max) * 100}%` }} /></div>
            </li>
          ))}
        </ol>
      </div>
    </div>
  )
}