import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api'
import { useAuth } from '../AuthContext'
import {
  buildUpdates, loadStudentData, loadStudentNotes, markAllSeen, readSeen,
} from '../studentUpdates'

export default function StudentUpdates() {
  const { user } = useAuth()
  const [state, setState] = useState({ loading: true, project: null, items: [], notes: [] })
  const [seenBefore] = useState(() => readSeen(user))   // what was already read before this visit

  useEffect(() => {
    Promise.all([loadStudentData(), loadStudentNotes()]).then(async ([{ project, progress }, notes]) => {
      // build the lists first (so new items are marked), then mark everything as read
      setState({ loading: false, project, items: buildUpdates(progress, user, seenBefore), notes })
      markAllSeen(user)
      if (notes.some((n) => !n.is_read)) {
        await api.post('/student/notifications/read-all/').catch(() => {})
      }
      window.dispatchEvent(new Event('notifications-changed'))
    })
  }, [user, seenBefore])

  const empty = !state.loading && state.items.length === 0 && state.notes.length === 0

  return (
    <div className="card">
      <h2>Notifications</h2>
      {state.loading && <p className="muted">Loading...</p>}
      {!state.loading && !state.project && (
        <p className="muted">You have no project yet. <Link to="/projects/new">Submit your project</Link></p>
      )}
      {empty && state.project && (
        <p className="muted">No updates yet. You will see group news, announcements, marks and deadlines here.</p>
      )}
      <ul className="notes">
        {state.notes.map((n) => (
          <li key={`n-${n.notification_id}`} className={n.is_read ? 'note' : 'note unread'}>
            <div>
              {n.kind === 'ASSIGNED' && <span className="status status-assessed">Supervisor</span>}
              {n.kind === 'ADDED' && <span className="status status-approved">Group</span>}
              {n.kind === 'ANNOUNCEMENT' && <span className="status status-submitted">Announcement</span>}
              {' '}{n.message}
            </div>
            <div className="muted">
              {new Date(n.created_at).toLocaleString()}{' '}
              {n.kind === 'ANNOUNCEMENT' && <Link to="/announcements">Read it &raquo;</Link>}
              {n.kind === 'ADDED' && n.project_id && <Link to={`/projects/${n.project_id}`}>Open the group &raquo;</Link>}
            </div>
          </li>
        ))}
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