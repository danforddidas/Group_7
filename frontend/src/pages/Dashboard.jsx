import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api'
import { useAuth } from '../AuthContext'
import { useSettings } from '../SettingsContext'
import BannerCarousel from '../components/BannerCarousel'
import ProjectCard from '../components/ProjectCard'
import StatCard from '../components/StatCard'
import MySupervisors from '../components/MySupervisors'
import StatusBadge from '../components/StatusBadge'

function StudentStats() {
  const { t } = useSettings()
  const [state, setState] = useState({ loading: true, project: null, summary: null })

  useEffect(() => {
    api.get('/projects/mine/')
      .then(async (res) => {
        let summary = null
        try {
          summary = (await api.get(`/projects/${res.data.project_id}/progress/`)).data.summary
        } catch { /* no progress yet */ }
        setState({ loading: false, project: res.data, summary })
      })
      .catch(() => setState({ loading: false, project: null, summary: null }))
  }, [])

  if (state.loading) return <p className="muted">Loading...</p>
  if (!state.project) {
    return (
      <div className="card">
        <p>{t('dash.noProject')}</p>
        <MySupervisors />
        <p><Link to="/projects/new" className="btn">{t('dash.submitNow')}</Link></p>
      </div>
    )
  }
  const s = state.summary
  return (
    <>
      <div className="stats">
        <StatCard label={t('stat.status')} value={state.project.status} color="blue"
                  hint={state.project.title} />
        <StatCard label={t('stat.milestones')} value={s ? s.milestones : '-'} color="orange" />
        <StatCard label={t('stat.submitted')} value={s ? s.submitted : '-'} color="green" />
        <StatCard label={t('stat.average')} value={s?.overall_average ?? '-'} color="blue" />
      </div>
      <div className="card">
        <h3>{state.project.is_group ? `My group ${state.project.group_no || ''}` : 'My project'}</h3>
        <p><b>{state.project.title}</b></p>
        <div className="two-col">
          <div>
            <h4>{state.project.is_group ? 'Group members' : 'Student'}</h4>
            <ul className="plain">
              {state.project.members.map((m) => (
                <li key={m.reg_no}>
                  {m.full_name} <span className="muted">{m.reg_no}</span>
                  {m.is_leader && <span className="status status-approved">Leader</span>}
                </li>
              ))}
            </ul>
          </div>
          <div>
            <h4>Supervised by</h4>
            <ul className="plain">
              {state.project.supervisor_details.map((s) => (
                <li key={s.supervisor_id}>{s.full_name} <span className="muted">{s.email}</span></li>
              ))}
            </ul>
          </div>
        </div>
        <p><Link to={`/projects/${state.project.project_id}`}>Open my project &raquo;</Link></p>
      </div>
    </>
  )
}

function SupervisorStats() {
  const { t } = useSettings()
  const [rows, setRows] = useState(null)
  const [unread, setUnread] = useState(0)

  useEffect(() => {
    api.get('/projects/supervised/').then((r) => setRows(r.data)).catch(() => setRows([]))
    api.get('/notifications/', { params: { unread: 1 } })
      .then((r) => setUnread(r.data.length)).catch(() => {})
  }, [])

  if (!rows) return <p className="muted">Loading...</p>
  const pending = rows.reduce((sum, p) => sum + p.pending_to_mark, 0)
  return (
    <>
      <div className="stats">
        <StatCard label={t('stat.supervised')} value={rows.length} color="blue" />
        <StatCard label={t('stat.pending')} value={pending} color="orange" />
        <StatCard label={t('stat.unread')} value={unread} color="green" />
      </div>
      {rows.length > 0 && (
        <div className="card">
          <h3>{t('stat.supervised')}</h3>
          <ul className="plain">
            {rows.map((p) => (
              <li key={p.project_id}>
                <Link to={`/projects/${p.project_id}`}>{p.title}</Link>
                <StatusBadge status={p.status} />
                {p.pending_to_mark > 0 && <span className="badge">{p.pending_to_mark} to mark</span>}
              </li>
            ))}
          </ul>
        </div>
      )}
    </>
  )
}

function AdminStats() {
  const { t } = useSettings()
  const [n, setN] = useState({ all: '-', ongoing: '-', approved: '-' })

  useEffect(() => {
    const count = (extra) => api.get('/projects/', { params: { page_size: 1, ...extra } })
      .then((r) => r.data.count).catch(() => '-')
    Promise.all([count({}), count({ status: 'Ongoing' }), count({ status: 'Approved' })])
      .then(([all, ongoing, approved]) => setN({ all, ongoing, approved }))
  }, [])

  return (
    <div className="stats">
      <StatCard label={t('stat.total')} value={n.all} color="blue" />
      <StatCard label={t('stat.ongoing')} value={n.ongoing} color="orange" />
      <StatCard label={t('stat.approved')} value={n.approved} color="green" />
    </div>
  )
}

export default function Dashboard() {
  const { user } = useAuth()
  const { t } = useSettings()
  const [latest, setLatest] = useState([])
  const [top, setTop] = useState([])

  useEffect(() => {
    api.get('/projects/', { params: { page_size: 4 } })
      .then((r) => setLatest(r.data.results)).catch(() => {})
    api.get('/reports/most-accessed/', { params: { by: 'project', limit: 5 } })
      .then((r) => setTop(r.data.results)).catch(() => {})
  }, [])

  return (
    <div>
      <h2 className="page-title">{t('dash.welcome')}, {user.full_name}</h2>
      <BannerCarousel />

      <div className="spacer" />
      {user.role === 'student' && <StudentStats />}
      {user.role === 'supervisor' && <SupervisorStats />}
      {user.role === 'admin' && <AdminStats />}

      <div className="two-col">
        <div className="card">
          <h3>{t('dash.latest')}</h3>
          {latest.length === 0 && <p className="muted">No projects yet.</p>}
          {latest.map((p) => (<ProjectCard key={p.project_id} project={p} />))}
          <p><Link to="/projects">See all projects &raquo;</Link></p>
        </div>
        <div className="card">
          <h3>{t('dash.topDownloads')}</h3>
          {top.length === 0 && <p className="muted">Nothing viewed or downloaded yet.</p>}
          <ol className="rank">
            {top.map((r) => (
              <li key={r.project_id}>
                <Link to={`/projects/${r.project_id}`}>{r.title}</Link>
                <span className="badge">{r.total}</span>
              </li>
            ))}
          </ol>
          <p><Link to="/downloads">See the full ranking &raquo;</Link></p>
        </div>
      </div>
    </div>
  )
}