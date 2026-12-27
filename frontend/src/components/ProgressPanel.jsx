import { useCallback, useEffect, useState } from 'react'
import api, { errorLines } from '../api'
import { saveFile } from '../files'
import StatCard from './StatCard'
import StatusBadge from './StatusBadge'

function MarkForm({ submissionId, mine, onDone, onError }) {
  const [marks, setMarks] = useState(mine ? String(mine.marks) : '')
  const [feedback, setFeedback] = useState(mine?.feedback || '')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    setBusy(true)
    try {
      await api.post(`/submissions/${submissionId}/assessments/`, {
        marks: marks === '' ? null : Number(marks), feedback,
      })
      onDone(mine ? 'Marks updated.' : 'Marks saved.')
    } catch (err) {
      onError(errorLines(err).join(' '))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="markform">
      <b>{mine ? 'Change your marks' : 'Give marks'}</b>
      <input type="number" min="0" max="100" value={marks} placeholder="Marks (0 to 100)"
             onChange={(e) => setMarks(e.target.value)} required />
      <input value={feedback} placeholder="Feedback (optional)"
             onChange={(e) => setFeedback(e.target.value)} />
      <button disabled={busy} className="small">{busy ? 'Saving...' : 'Save marks'}</button>
    </form>
  )
}

function UploadWork({ milestoneId, onDone, onError }) {
  const [file, setFile] = useState(null)
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    if (!file) return
    setBusy(true)
    try {
      const fd = new FormData()
      fd.append('file', file)
      await api.post(`/milestones/${milestoneId}/submissions/`, fd)
      onDone('Work submitted. Your supervisors were notified.')
    } catch (err) {
      onError(errorLines(err).join(' '))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit} className="markform">
      <b>Submit your work</b>
      <input type="file" onChange={(e) => setFile(e.target.files[0])} required />
      <button disabled={busy} className="small">{busy ? 'Uploading...' : 'Submit'}</button>
    </form>
  )
}

export default function ProgressPanel({ project, user }) {
  const [data, setData] = useState(null)
  const [denied, setDenied] = useState('')
  const [msg, setMsg] = useState({ type: '', text: '' })
  const [newTitle, setNewTitle] = useState('')
  const [newDue, setNewDue] = useState('')

  const isMember = project.members.some((m) => m.reg_no === user.reg_no)
  const isSup = user.role === 'supervisor' &&
    project.supervisor_details.some((s) => s.supervisor_id === user.profile?.supervisor_id)
  const canEditMilestones = isSup || user.role === 'admin'

  const load = useCallback(() => {
    return api.get(`/projects/${project.project_id}/progress/`)
      .then((res) => { setData(res.data); setDenied('') })
      .catch((err) => {
        if (err.response?.status === 403) {
          setDenied('Only the project team, its supervisors and the admin can see progress.')
        } else {
          setMsg({ type: 'error', text: errorLines(err).join(' ') })
        }
      })
  }, [project.project_id])

  useEffect(() => { load() }, [load])

  const ok = (text) => { setMsg({ type: 'ok', text }); load() }
  const fail = (text) => setMsg({ type: 'error', text })

  async function addMilestone(e) {
    e.preventDefault()
    setMsg({ type: '', text: '' })
    try {
      await api.post(`/projects/${project.project_id}/milestones/`, { title: newTitle, due_date: newDue })
      setNewTitle('')
      setNewDue('')
      ok('Milestone added.')
    } catch (err) {
      fail(errorLines(err).join(' '))
    }
  }

  async function removeMilestone(m) {
    if (!window.confirm(`Delete milestone "${m.title}" and its submissions?`)) return
    try {
      await api.delete(`/milestones/${m.milestone_id}/`)
      ok('Milestone deleted.')
    } catch (err) {
      fail(errorLines(err).join(' '))
    }
  }

  async function download(sub) {
    try {
      await saveFile(`/submissions/${sub.submission_id}/download/`, sub.filename)
    } catch (e) {
      fail(e.message)
    }
  }

  if (denied) return <p className="muted">{denied}</p>
  if (!data) return <p className="muted">Loading...</p>
  const s = data.summary

  return (
    <div>
      {msg.text && <p className={msg.type === 'ok' ? 'ok' : 'error'}>{msg.text}</p>}

      <div className="stats">
        <StatCard label="Milestones" value={s.milestones} color="blue" />
        <StatCard label="Submitted" value={s.submitted} color="orange" />
        <StatCard label="Assessed" value={s.assessed} color="green" />
        <StatCard label="Average mark" value={s.overall_average ?? '-'} color="blue" />
      </div>

      {data.milestones.length === 0 && <p className="muted">No milestones yet.</p>}

      {data.milestones.map((m) => {
        const sub = m.latest_submission
        const mine = sub?.assessments.find((a) => a.assessor === user.profile?.supervisor_id)
        return (
          <div className="milestone" key={m.milestone_id}>
            <div className="ms-head">
              <b>{m.title}</b>
              <span className="muted">Due {m.due_date}</span>
              <StatusBadge status={m.status} />
              {m.overdue && <span className="status status-rejected">Overdue</span>}
              {m.average_marks !== null && <span className="muted">Average {m.average_marks}</span>}
              {canEditMilestones && (
                <button type="button" className="small danger" onClick={() => removeMilestone(m)}>
                  Delete
                </button>
              )}
            </div>

            {sub && (
              <div className="ms-body">
                <div>
                  Latest work: <b>{sub.filename}</b>
                  <span className="muted"> &middot; {new Date(sub.submitted_at).toLocaleString()}</span>
                  {sub.is_late && <span className="status status-rejected">Late</span>}
                  <button type="button" className="small alt" onClick={() => download(sub)}>Download</button>
                </div>
                {sub.assessments.map((a) => (
                  <div className="mark" key={a.assessment_id}>
                    <b>{a.marks}/100</b> by {a.assessor_name}
                    {a.feedback && <span className="muted"> &mdash; {a.feedback}</span>}
                  </div>
                ))}
                {isSup && (
                  <MarkForm key={`${sub.submission_id}-${mine?.marks}`} submissionId={sub.submission_id}
                            mine={mine} onDone={ok} onError={fail} />
                )}
              </div>
            )}

            {isMember && <UploadWork milestoneId={m.milestone_id} onDone={ok} onError={fail} />}
          </div>
        )
      })}

      {canEditMilestones && (
        <form onSubmit={addMilestone} className="upload">
          <h4>Add a milestone</h4>
          <input value={newTitle} onChange={(e) => setNewTitle(e.target.value)}
                 placeholder="e.g. Proposal, Progress report, Final report" required />
          <input type="date" value={newDue} onChange={(e) => setNewDue(e.target.value)} required />
          <button>Add milestone</button>
        </form>
      )}
    </div>
  )
}