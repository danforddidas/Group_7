import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api, { errorLines } from '../api'
import StatusBadge from '../components/StatusBadge'

export default function Supervised() {
  const [rows, setRows] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/projects/supervised/')
      .then((r) => setRows(r.data))
      .catch((err) => setError(errorLines(err).join(' ')))
  }, [])

  return (
    <div>
      <h2 className="page-title">Supervised projects</h2>
      {error && <p className="error">{error}</p>}
      {!rows && !error && <p className="muted">Loading...</p>}
      {rows && rows.length === 0 && <div className="card">You do not supervise any project yet.</div>}
      {rows && rows.length > 0 && (
        <>
          <div className="stats">
            <div className="stat-card"><b>{rows.length}</b><span>Projects supervised</span></div>
            <div className="stat-card"><b>{rows.filter((p) => p.is_group).length}</b><span>Group projects</span></div>
            <div className="stat-card"><b>{rows.filter((p) => !p.is_group).length}</b><span>Individual projects</span></div>
          </div>
          <div className="card">
          <table className="table">
            <thead>
              <tr><th>Project</th><th>Type</th><th>Members</th><th>Year</th><th>Status</th><th>Waiting for your marks</th></tr>
            </thead>
            <tbody>
              {rows.map((p) => (
                <tr key={p.project_id}>
                  <td>
                    <Link to={`/projects/${p.project_id}`}>{p.title}</Link>
                    {p.group_number && <><br /><small>{p.group_number}</small></>}
                  </td>
                  <td>{p.is_group ? 'Group' : 'Individual'}</td>
                  <td>{p.member_count}</td>
                  <td>{p.academic_year}</td>
                  <td><StatusBadge status={p.status} /></td>
                  <td>{p.pending_to_mark > 0 ? <span className="badge">{p.pending_to_mark}</span> : '0'}</td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
        </>
      )}
    </div>
  )
}