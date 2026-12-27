import { useEffect, useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import api from '../api'

export default function MyProject() {
  const [state, setState] = useState({ loading: true, id: null })

  useEffect(() => {
    api.get('/projects/mine/')
      .then((res) => setState({ loading: false, id: res.data.project_id }))
      .catch(() => setState({ loading: false, id: null }))
  }, [])

  if (state.loading) return <p className="muted">Loading...</p>
  if (state.id) return <Navigate to={`/projects/${state.id}`} replace />
  return (
    <div className="card">
      <h2>My project</h2>
      <p>You have not submitted or joined a project yet.</p>
      <Link to="/projects/new" className="btn">Submit your project</Link>
    </div>
  )
}