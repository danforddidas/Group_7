import { useEffect, useState } from 'react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import api from '../api'
import { useAuth } from '../AuthContext'
import { buildUpdates, countNew, loadStudentData, loadStudentNotes } from '../studentUpdates'
import Sidebar from './Sidebar'
import { initials } from '../initials'

const WIDE = 900

export default function AppLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [open, setOpen] = useState(() => window.innerWidth >= WIDE)
  const [unread, setUnread] = useState(0)
  const [announceUnread, setAnnounceUnread] = useState(0)

  // on a phone, close the menu after choosing a page
  useEffect(() => {
    if (window.innerWidth < WIDE) setOpen(false)
  }, [location.pathname])

  // unread count for the bell: supervisors = new submissions, students = new marks + messages
  useEffect(() => {
    if (user.role === 'admin') return
    const load = () => {
      if (user.role === 'supervisor') {
        api.get('/notifications/', { params: { unread: 1 } })
          .then((res) => setUnread(res.data.length))
          .catch(() => {})
      } else {
        Promise.all([loadStudentData(), loadStudentNotes()]).then(([{ progress }, notes]) => {
          const fresh = notes.filter((n) => !n.is_read)
          setUnread(countNew(buildUpdates(progress, user)) + fresh.length)
          setAnnounceUnread(fresh.filter((n) => n.kind === 'ANNOUNCEMENT').length)
        })
      }
    }
    load()
    window.addEventListener('notifications-changed', load)
    return () => window.removeEventListener('notifications-changed', load)
  }, [user, location.pathname])

  function handleLogout() {
    logout()
    navigate('/login')
  }

  return (
    <div className={open ? 'app sidebar-open' : 'app'}>
      <Sidebar open={open} unread={unread} announceUnread={announceUnread} onLogout={handleLogout} />
      {open && <div className="overlay" onClick={() => setOpen(false)} />}

      <div className="main">
        <header className="topbar">
          <button type="button" className="burger" aria-label="Menu" onClick={() => setOpen(!open)}>
            <span /><span /><span />
            {unread > 0 && !open && <i className="dot-badge" />}
          </button>
          <div className="top-right">
            {user.role !== 'admin' && (
              <Link to="/notifications" className="bell" title="Notifications">
                &#128276;{unread > 0 && <span className="badge">{unread}</span>}
              </Link>
            )}
            <Link to="/profile" className="me">
              <span className="avatar">{initials(user.full_name)}</span>
              <span className="me-text">{user.full_name}<small>{user.role}</small></span>
            </Link>
          </div>
        </header>
        <div className="content">
          <Outlet />
        </div>
      </div>
    </div>
  )
}