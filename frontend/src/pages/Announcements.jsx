import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api, { errorLines } from '../api'
import StatCard from '../components/StatCard'
import { saveFile } from '../files'

const when = (d) => new Date(d).toLocaleString()

function sentText(s) {
  const parts = []
  if (s.groups) parts.push(`${s.groups} group(s)`)
  if (s.individuals) parts.push(`${s.individuals} individual(s)`)
  if (s.supervisors) parts.push(`${s.supervisors} supervisor(s)`)
  parts.push(`${s.students} student(s)`)
  return parts.join(', ')
}

function FileButton({ item }) {
  const [msg, setMsg] = useState('')
  if (!item.filename) return null
  return (
    <span>
      <button type="button" className="small alt"
              onClick={() => saveFile(`/announcements/${item.announcement_id}/file/`, item.filename)
                .catch((e) => setMsg(e.message))}>
        Download {item.filename}
      </button>
      {msg && <span className="error">{msg}</span>}
    </span>
  )
}

function Meeting({ at }) {
  if (!at) return null
  return <div><span className="status status-approved">Meeting</span> {when(at)}</div>
}

/* ------------- supervisor and admin (the ones who can write) ------------- */
function Writer({ admin = false }) {
  const [data, setData] = useState(null)
  const [info, setInfo] = useState({ projects: [], waiting_students: 0, all_students: 0, all_supervisors: 0 })
  const [title, setTitle] = useState('')
  const [message, setMessage] = useState('')
  const [meeting, setMeeting] = useState('')
  const [file, setFile] = useState(null)
  const [chosen, setChosen] = useState([])
  const [toWaiting, setToWaiting] = useState(false)
  const [toSupervisors, setToSupervisors] = useState(false)
  const [toStudents, setToStudents] = useState(false)
  const [errors, setErrors] = useState([])
  const [okText, setOkText] = useState('')
  const [busy, setBusy] = useState(false)
  const [fileKey, setFileKey] = useState(0)
  const [find, setFind] = useState('')

  const load = useCallback(() => {
    api.get('/announcements/').then((r) => setData(r.data)).catch((e) => setErrors(errorLines(e)))
    api.get('/announcements/targets/').then((r) => setInfo(r.data)).catch(() => {})
  }, [])
  useEffect(() => { load() }, [load])

  const targets = info.projects
  const toggle = (id) => setChosen((c) => (c.includes(id) ? c.filter((x) => x !== id) : [...c, id]))
  const pick = (filter) => setChosen(targets.filter(filter).map((t) => t.project_id))

  const picked = targets.filter((t) => chosen.includes(t.project_id))
  const groups = picked.filter((t) => t.is_group).length
  const projectStudents = picked.reduce((n, t) => n + t.member_count, 0)
  const nothing = chosen.length === 0 && !toWaiting && !toSupervisors && !toStudents

  async function send(e) {
    e.preventDefault()
    setErrors([])
    setOkText('')
    setBusy(true)
    try {
      const fd = new FormData()
      fd.append('title', title)
      fd.append('message', message)
      if (meeting) fd.append('meeting_at', meeting)
      chosen.forEach((id) => fd.append('project_ids', id))
      if (toWaiting) fd.append('to_waiting', '1')
      if (toSupervisors) fd.append('to_supervisors', '1')
      if (toStudents) fd.append('to_students', '1')
      if (file) fd.append('file', file)
      const { data: sent } = await api.post('/announcements/', fd)
      setOkText(`Sent to ${sentText(sent.sent)}. Each of them was notified.`)
      setTitle(''); setMessage(''); setMeeting(''); setFile(null); setChosen([])
      setToWaiting(false); setToSupervisors(false); setToStudents(false)
      setFileKey((k) => k + 1)
      load()
      window.dispatchEvent(new Event('notifications-changed'))
    } catch (err) {
      setErrors(errorLines(err))
    } finally {
      setBusy(false)
    }
  }

  async function remove(id) {
    if (!window.confirm('Delete this announcement? People will no longer see it.')) return
    try {
      await api.delete(`/announcements/${id}/`)
      load()
    } catch (err) {
      setErrors(errorLines(err))
    }
  }

  if (!data) return <p className="muted">Loading...</p>
  const s = data.summary
  const shown = targets.filter((t) => `${t.group_no || ''} ${t.title}`.toLowerCase().includes(find.toLowerCase()))
  return (
    <div>
      <h2 className="page-title">Announcements</h2>
      {s && (
        <div className="stats">
          <StatCard label="Students assigned to you" value={s.assigned_students} color="blue" />
          <StatCard label="Individual projects" value={s.individual_projects} color="orange" />
          <StatCard label="Group projects" value={s.group_projects} color="green" />
        </div>
      )}

      <form className="card" onSubmit={send}>
        <h3>New announcement</h3>
        <p className="muted">
          {admin
            ? 'As admin you can send to all supervisors, to all students, to everyone, or to chosen groups and individuals.'
            : 'You can send to the students you supervise. Only the ones you choose receive it.'}
        </p>
        {okText && <p className="ok">{okText}</p>}
        {errors.map((m, i) => (<p className="error" key={i}>{m}</p>))}

        <label>Title</label>
        <input value={title} maxLength={200} required placeholder="e.g. Titles that passed"
               onChange={(e) => setTitle(e.target.value)} />
        <label>Message</label>
        <textarea rows={4} value={message} required
                  placeholder="e.g. These titles are accepted. Start chapter one."
                  onChange={(e) => setMessage(e.target.value)} />
        <label>Meeting time (optional)</label>
        <input type="datetime-local" value={meeting} onChange={(e) => setMeeting(e.target.value)} />
        <label>File (optional: PDF, Word, picture ...)</label>
        <input key={fileKey} type="file"
               accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.zip,.png,.jpg,.jpeg"
               onChange={(e) => setFile(e.target.files[0] || null)} />

        <label>Send to</label>
        {admin && (
          <div>
            <label className="inline">
              <input type="checkbox" checked={toSupervisors} onChange={(e) => setToSupervisors(e.target.checked)} />
              {' '}All supervisors <span className="muted">({info.all_supervisors})</span>
            </label>
            <br />
            <label className="inline">
              <input type="checkbox" checked={toStudents} onChange={(e) => setToStudents(e.target.checked)} />
              {' '}All students, even those without a project <span className="muted">({info.all_students})</span>
            </label>
          </div>
        )}
        {!admin && (
          <label className="inline">
            <input type="checkbox" checked={toWaiting} onChange={(e) => setToWaiting(e.target.checked)} />
            {' '}My students who have not submitted a project yet <span className="muted">({info.waiting_students})</span>
          </label>
        )}
        <p className="muted">{admin ? 'Or choose projects:' : 'Groups and individuals you supervise:'}</p>
        <div className="chips">
          <button type="button" className="chip" onClick={() => pick(() => true)}>All projects</button>
          <button type="button" className="chip" onClick={() => pick((t) => t.is_group)}>All groups</button>
          <button type="button" className="chip" onClick={() => pick((t) => !t.is_group)}>All individuals</button>
          <button type="button" className="chip" onClick={() => setChosen([])}>Clear</button>
        </div>
        {targets.length === 0 && (
          <p className="muted">{admin ? 'There are no projects yet.' : 'You do not supervise any project yet.'}</p>
        )}
        {targets.length > 8 && (
          <input value={find} placeholder="Find a group or title..." onChange={(e) => setFind(e.target.value)} />
        )}
        <ul className="target-list">
          {shown.map((t) => (
            <li key={t.project_id}>
              <label className="inline">
                <input type="checkbox" checked={chosen.includes(t.project_id)}
                       onChange={() => toggle(t.project_id)} />
                {' '}
                <span className={t.is_group ? 'tag' : 'tag tag-solo'}>{t.is_group ? t.group_no : 'Individual'}</span>
                {' '}{t.title} <span className="muted">({t.member_count} student{t.member_count === 1 ? '' : 's'})</span>
              </label>
            </li>
          ))}
        </ul>
        <p className="muted">
          Chosen projects: {groups} group(s), {picked.length - groups} individual(s), {projectStudents} student(s)
        </p>
        <button disabled={busy || nothing}>{busy ? 'Sending...' : 'Send announcement'}</button>
      </form>

      {!admin && data.received && data.received.length > 0 && (
        <>
          <div className="spacer" />
          <div className="card">
            <h3>From the admin</h3>
            <ul className="notes">
              {data.received.map((a) => (
                <li key={a.announcement_id} className="note">
                  <b>{a.title}</b> <span className="muted">from {a.from} &middot; {when(a.created_at)}</span>
                  <div style={{ whiteSpace: 'pre-wrap' }}>{a.message}</div>
                  <Meeting at={a.meeting_at} />
                  <FileButton item={a} />
                </li>
              ))}
            </ul>
          </div>
        </>
      )}

      <div className="spacer" />
      <div className="card">
        <h3>{admin ? 'All announcements' : 'Sent announcements'}</h3>
        {data.announcements.length === 0 && (
          <p className="muted">{admin ? 'Nothing has been sent yet.' : 'You have not sent any yet.'}</p>
        )}
        <ul className="notes">
          {data.announcements.map((a) => (
            <li key={a.announcement_id} className="note">
              <b>{a.title}</b>{' '}
              <span className="muted">{admin ? `from ${a.from} \u00b7 ` : ''}{when(a.created_at)}</span>
              <div style={{ whiteSpace: 'pre-wrap' }}>{a.message}</div>
              <Meeting at={a.meeting_at} />
              <div>
                {a.targets.map((t) => (
                  <span key={t.project_id} className="tag">{t.is_group ? t.group_no : 'Individual'}: {t.title}</span>
                ))}
              </div>
              <div className="muted">Delivered to {sentText(a.sent)}</div>
              <FileButton item={a} />
              <button type="button" className="small danger" onClick={() => remove(a.announcement_id)}>Delete</button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

/* ----------------------------- student ------------------------------ */
function StudentView() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [fresh] = useState(() => new Set())      // the ones that were unread when the page opened

  useEffect(() => {
    api.get('/announcements/')
      .then(async (r) => {
        r.data.announcements.filter((a) => !a.is_read).forEach((a) => fresh.add(a.announcement_id))
        setData(r.data)
        // opening the page = reading them
        await Promise.all(r.data.announcements.filter((a) => !a.is_read)
          .map((a) => api.post(`/announcements/${a.announcement_id}/read/`).catch(() => {})))
        window.dispatchEvent(new Event('notifications-changed'))
      })
      .catch((e) => setError(errorLines(e).join(' ')))
  }, [fresh])

  if (error) return <p className="error">{error}</p>
  if (!data) return <p className="muted">Loading...</p>
  const p = data.project
  return (
    <div>
      <h2 className="page-title">Announcements</h2>
      {!p && (
        <p className="muted">
          You are not in a project yet. <Link to="/projects/new">Submit your project</Link>
        </p>
      )}
      {p && (
        <p className="muted">
          Your {p.is_group ? `group ${p.group_no}` : 'project'}:
          {' '}<Link to={`/projects/${p.project_id}`}>{p.title}</Link>
        </p>
      )}
      <div className="card">
        {data.announcements.length === 0 && <p className="muted">No announcements for you yet.</p>}
        <ul className="notes">
          {data.announcements.map((a) => (
            <li key={a.announcement_id} className={fresh.has(a.announcement_id) ? 'note unread' : 'note'}>
              <b>{a.title}</b>{' '}
              {fresh.has(a.announcement_id) && <span className="status status-submitted">New</span>}
              <div className="muted">From {a.from} &middot; {when(a.created_at)}</div>
              <div style={{ whiteSpace: 'pre-wrap' }}>{a.message}</div>
              <Meeting at={a.meeting_at} />
              <FileButton item={a} />
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}

/* The server tells us who we are, so the right page is always shown */
export default function Announcements() {
  const [role, setRole] = useState(null)

  useEffect(() => {
    api.get('/announcements/')
      .then((r) => setRole(r.data.role))
      .catch(() => setRole('none'))
  }, [])

  if (!role) return <p className="muted">Loading...</p>
  if (role === 'supervisor') return <Writer />
  if (role === 'student') return <StudentView />
  if (role === 'admin') return <Writer admin />
  return (
    <div className="card">
      <p>You cannot use this page with this account.</p>
    </div>
  )
}