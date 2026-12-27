import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../AuthContext'
import { buildUpdates, loadStudentData, markAllSeen, readSeen } from '../studentUpdates'

export default function StudentUpdates() {
  const { user } = useAuth()
  const [state, setState] = useState({ loading: true, project: null, items: [] })
  const [seenBefore] = useState(() => readSeen(user))   // what was already read before this visit

  useEffect(() => {
    loadStudentData().then(({ project, progress }) => {
      // build the list first (so new items are marked), then mark everything as seen
      setState({ loading: false, project, items: buildUpdates(progress, user, seenBefore) })
      markAllSeen(user)
      window.dispatchEvent(new Event('notifications-changed'))
    })
  }, [user, seenBefore])

  return (
    <div className="card">
      <h2>Notifications</h2>
      {state.loading && <p className="muted">Loading...</p>}
      {!state.loading && !state.project && (
        <p className="muted">You have no project yet. <Link to="/projects/new">Submit your project</Link></p>
      )}
      {!state.loading && state.project && state.items.length === 0 && (
        <p className="muted">No updates yet. You will see your marks and deadlines here.</p>
      )}
      <ul className="notes">
        {state.items.map((n) => (
          <li key={n.id} className={n.isNew ? 'note unread' : 'note'}>
            <div>
              {n.kind === 'mark' && <span className="status status-assessed">New marks</span>}
              {n.kind === 'due' && <span className="status status-submitted">Deadline soon</span>}
              {n.kind === 'overdue' && <span className="status status-rejected">Overdue</span>}
              {' '}{n.text}
            </div>
            {n.note && <div className="muted">Feedback: {n.note}</div>}
            {n.when && <div className="muted">{new Date(n.when).toLocaleString()}</div>}
          </li>
        ))}
      </ul>
      {state.project && (
        <p><Link to={`/projects/${state.project.project_id}`}>Open my project &raquo;</Link></p>
      )}
    </div>
  )
}