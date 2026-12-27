import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { loadStudentData } from '../studentUpdates'
import StatCard from '../components/StatCard'
import StatusBadge from '../components/StatusBadge'

export default function MyMarks() {
  const [state, setState] = useState({ loading: true, project: null, progress: null })

  useEffect(() => {
    loadStudentData().then((d) => setState({ loading: false, ...d }))
  }, [])

  if (state.loading) return <p className="muted">Loading...</p>
  if (!state.project) {
    return (
      <div className="card">
        <h2>My marks</h2>
        <p>You have no project yet. <Link to="/projects/new">Submit your project</Link></p>
      </div>
    )
  }

  const { summary, milestones } = state.progress
  return (
    <div>
      <h2 className="page-title">My marks</h2>
      <p className="muted">{state.project.title}</p>

      <div className="stats">
        <StatCard label="Milestones" value={summary.milestones} color="blue" />
        <StatCard label="Submitted" value={summary.submitted} color="orange" />
        <StatCard label="Marked" value={summary.assessed} color="green" />
        <StatCard label="Average mark" value={summary.overall_average ?? '-'} color="blue" />
      </div>

      <div className="card">
        {milestones.length === 0 && <p className="muted">Your supervisors have not added milestones yet.</p>}
        {milestones.length > 0 && (
          <table className="table">
            <thead>
              <tr><th>Milestone</th><th>Due</th><th>Status</th><th>Marks</th><th>Average</th></tr>
            </thead>
            <tbody>
              {milestones.map((m) => {
                const sub = m.latest_submission
                return (
                  <tr key={m.milestone_id}>
                    <td>{m.title}</td>
                    <td>{m.due_date}</td>
                    <td>
                      <StatusBadge status={m.status} />
                      {sub?.is_late && <span className="status status-rejected">Late</span>}
                    </td>
                    <td>
                      {sub && sub.assessments.length > 0 ? sub.assessments.map((a) => (
                        <div key={a.assessment_id}>
                          <b>{a.marks}/100</b> <span className="muted">{a.assessor_name}</span>
                          {a.feedback && <div className="muted">&ldquo;{a.feedback}&rdquo;</div>}
                        </div>
                      )) : <span className="muted">-</span>}
                    </td>
                    <td>{m.average_marks ?? '-'}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
        <p><Link to={`/projects/${state.project.project_id}`}>Open my project to submit work &raquo;</Link></p>
      </div>
    </div>
  )
}