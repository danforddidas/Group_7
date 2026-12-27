import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api, { errorLines } from '../api'

export default function Notifications() {
  const [notifications, setNotifications] = useState(null)
  const [error, setError] = useState('')
  const [marking, setMarking] = useState(null)

  useEffect(() => {
    api.get('/notifications/')
      .then((response) => setNotifications(response.data))
      .catch((err) => setError(errorLines(err).join(' ')))
  }, [])

  async function markAsRead(notification) {
    if (notification.is_read) return

    setMarking(notification.notification_id)
    setError('')

    try {
      await api.post(`/notifications/${notification.notification_id}/read/`)
      setNotifications((current) =>
        current.map((item) =>
          item.notification_id === notification.notification_id
            ? { ...item, is_read: true }
            : item
        )
      )
      window.dispatchEvent(new Event('notifications-changed'))
    } catch (err) {
      setError(errorLines(err).join(' '))
    } finally {
      setMarking(null)
    }
  }

  return (
    <div>
      <h2 className="page-title">Notifications</h2>

      {error && <p className="error">{error}</p>}
      {!notifications && !error && <p className="muted">Loading...</p>}

      {notifications && notifications.length === 0 && (
        <div className="card">You have no notifications.</div>
      )}

      {notifications && notifications.length > 0 && (
        <div className="card">
          {notifications.map((notification) => (
            <div
              key={notification.notification_id}
              className={notification.is_read ? 'notification' : 'notification unread'}
            >
              <div>
                <p>{notification.message}</p>

                {notification.project && (
                  <Link to={`/projects/${notification.project}`}>
                    {notification.project_title}
                  </Link>
                )}

                <small className="muted">
                  {new Date(notification.created_at).toLocaleString()}
                </small>
              </div>

              {!notification.is_read && (
                <button
                  type="button"
                  className="btn"
                  disabled={marking === notification.notification_id}
                  onClick={() => markAsRead(notification)}
                >
                  {marking === notification.notification_id
                    ? 'Marking...'
                    : 'Mark as read'}
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}