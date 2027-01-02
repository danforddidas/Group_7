import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import api, { errorLines } from '../api'
import { useAuth } from '../AuthContext'
import DocumentsPanel from '../components/DocumentsPanel'
import ProgressPanel from '../components/ProgressPanel'
import StatusBadge from '../components/StatusBadge'

export default function ProjectDetail() {
  const { id } = useParams()
  const { user } = useAuth()
  const failed = useLocation().state?.failed ?? []
  const [project, setProject] = useState(null)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('documents')

  useEffect(() => {
    api.get(`/projects/${id}/`)
      .then((res) => setProject(res.data))
      .catch((err) => setError(err.response?.status === 404
        ? 'Project not found.' : errorLines(err).join(' ')))
  }, [id])

  if (error) return <p className="error">{error}</p>
  if (!project) return <p className="muted">Loading...</p>

  const isMember = project.members.some((m) => m.reg_no === user.reg_no)
  const canManage = isMember || user.role === 'admin'

  return (
    <div>
      <p><Link to="/projects">&laquo; All projects</Link></p>
      {failed.length > 0 && (
        <div className="error">
          Project saved, but these attachments were not uploaded:
          <ul className="plain">{failed.map((m) => (<li key={m}>{m}</li>))}</ul>
          Add them again in the Documents tab below.
        </div>
      )}
      <div className="card">
        <div className="pc-head">
          <h2 style={{ margin: 0 }}>{project.title}</h2>
          <StatusBadge status={project.status} />
        </div>
        <p className="muted">
          {project.area} &middot; {project.academic_year} &middot; {project.programme_name}
          &middot; {project.is_group ? `Group project ${project.group_no || ''}` : 'Individual project'}
        </p>
        <div>
          {project.technologies.map((t) => (<span className="tag" key={t}>{t}</span>))}
        </div>

        <div className="two-col">
          <div>
            <h4>Students</h4>
            <ul className="plain">
              {project.members.map((m) => (
                <li key={m.reg_no}>
                  {m.full_name} <span className="muted">{m.reg_no}</span>
                  {m.is_leader && <span className="status status-approved">Leader</span>}
                  {m.added_at && !m.is_leader && (
                    <div className="muted">Added on {new Date(m.added_at).toLocaleDateString()}</div>
                  )}
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h4>Supervisors</h4>
            <ul className="plain">
              {project.supervisor_details.map((s) => (
                <li key={s.supervisor_id}>
                  {s.full_name}
                  <div className="muted">{s.department} &middot; <a href={`mailto:${s.email}`}>{s.email}</a></div>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>

      <div className="spacer" />
      <div className="card">
        <div className="tabs">
          <button type="button" className={tab === 'documents' ? 'tab active' : 'tab'}
                  onClick={() => setTab('documents')}>Documents</button>
          <button type="button" className={tab === 'progress' ? 'tab active' : 'tab'}
                  onClick={() => setTab('progress')}>Milestones and marks</button>
        </div>
        {tab === 'documents'
          ? <DocumentsPanel projectId={project.project_id} canManage={canManage} />
          : <ProgressPanel project={project} user={user} />}
      </div>
    </div>
  )
}