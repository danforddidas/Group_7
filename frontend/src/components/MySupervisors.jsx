import { useEffect, useState } from 'react'
import api from '../api'

// The supervisors the system assigned to the logged-in student (nobody has to choose them)
export default function MySupervisors({ title = 'Your supervisors' }) {
  const [list, setList] = useState(null)

  useEffect(() => {
    api.get('/my-supervisors/').then((r) => setList(r.data)).catch(() => setList([]))
  }, [])

  if (!list) return null
  return (
    <div>
      <h4>{title}</h4>
      {list.length === 0 && (
        <p className="muted">
          No supervisor has been assigned yet. You will get one automatically as soon as a supervisor
          is added to your school.
        </p>
      )}
      <ul className="plain">
        {list.map((s) => (
          <li key={s.supervisor_id}>
            {s.full_name} <span className="muted">{s.department} &middot; {s.email}</span>
            <div className="muted">Assigned on {new Date(s.assigned_at).toLocaleString()}</div>
          </li>
        ))}
      </ul>
    </div>
  )
}