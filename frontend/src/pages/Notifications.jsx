import { useEffect, useState } from 'react'
import api, { errorLines } from '../api'

export default function Notifications() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/notifications/')
      .then((res) => setItems(res.data))
      .catch((err) => setError(errorLines(err).join(' ')))
      .finally(() => setLoading(false))
  }, [])

  async function markRead(id) {
    try {
      await api.post(`/notifications/${id}/read/`)
      setItems((list) => list.map((n) => (n.notification_id === id ? { ...n, is_read: true } : n)))
      window.dispatchEvent(new Event('notifications-changed'))
    } catch (err) {
      setError(errorLines(err).join(' '))
    }
  }

  return (
    <div className="card">
      <h2>Notifications</h2>
      {loading && <p className="muted">Loading...</p>}
      {error && <p className="error">{error}</p>}
      {!loading && !error && items.length === 0 && <p className="muted">No notifications yet.</p>}
      <ul className="notes">
        {items.map((n) => (
          <li key={n.notification_id} className={n.is_read ? 'note' : 'note unread'}>
            <div>{n.message}</div>
            <div className="muted">
              {n.project_title ? `${n.project_title} \u00b7 ` : ''}{new Date(n.created_at).toLocaleString()}
            </div>
            {!n.is_read && (
              <button type="button" className="small" onClick={() => markRead(n.notification_id)}>
                Mark as read
              </button>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}