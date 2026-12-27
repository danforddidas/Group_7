
import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../AuthContext'

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)

  function handleLogout() {
    setMenuOpen(false)
    logout()
    navigate('/login')
  }

  function closeMenu() {
    setMenuOpen(false)
  }

  const commonLinks = [
    { name: 'Dashboard', path: '/', icon: '⌂' },
    { name: 'My Profile', path: '/profile', icon: '👤' },
    { name: 'Notifications', path: '/notifications', icon: '🔔' },
    { name: 'Quick Search', path: '/search', icon: '⌕' },
  ]

  const roleLinks = {
    student: [
      { name: 'My Projects', path: '/my-projects', icon: '📁' },
      { name: 'Submit Project', path: '/submit-project', icon: '＋' },
      { name: 'Bookmarks', path: '/bookmarks', icon: '☆' },
    ],
    supervisor: [
      { name: 'Assigned Projects', path: '/assigned-projects', icon: '📁' },
      { name: 'Review Projects', path: '/review-projects', icon: '✓' },
      { name: 'Students', path: '/students', icon: '👥' },
    ],
    admin: [
      { name: 'Manage Users', path: '/manage-users', icon: '👥' },
      { name: 'Manage Projects', path: '/manage-projects', icon: '📁' },
      { name: 'System Settings', path: '/settings', icon: '⚙' },
    ],
  }

  const links = [
    ...commonLinks,
    ...(user ? roleLinks[user.role] || [] : []),
  ]

  return (
    <>
      <nav className="navbar">

        <button
          className="menu-toggle"
          onClick={() => setMenuOpen(true)}
          aria-label="Open navigation menu"
        >
          ☰
        </button>

        <Link to="/" className="brand">
          SPR
          <span>Student Project Repository</span>
        </Link>

        <div className="navbar-right">
          {user ? (
            <>
              <Link to="/notifications" className="notification-icon">
                🔔
              </Link>
              <span className="who">
                {user.full_name}
              </span>
            </>
          ) : (
            <>
              <Link to="/login">Login</Link>
              <Link to="/register" className="register-link">
                Register
              </Link>
            </>
          )}
        </div>
      </nav>

      {/* Background overlay */}
      {menuOpen && (
        <div
          className="menu-overlay"
          onClick={closeMenu}
        />
      )}

      {/* Sliding navigation drawer */}
      <aside className={`sidebar ${menuOpen ? 'open' : ''}`}>

        <div className="sidebar-header">
          <div>
            <h2>SPR</h2>
            <p>Student Project Repository</p>
          </div>

          <button
            className="close-menu"
            onClick={closeMenu}
            aria-label="Close menu"
          >
            ×
          </button>
        </div>

        {user && (
          <div className="sidebar-user">
            <div className="user-avatar">
              {user.full_name?.charAt(0)?.toUpperCase() || 'U'}
            </div>
            <div>
              <strong>{user.full_name}</strong>
              <p>{user.role}</p>
            </div>
          </div>
        )}

        <div className="sidebar-links">
          <p className="menu-label">MAIN MENU</p>

          {user ? (
            links.map((item) => (
              <Link
                key={item.path}
                to={item.path}
                className="sidebar-link"
                onClick={closeMenu}
              >
                <span className="menu-icon">{item.icon}</span>
                {item.name}
              </Link>
            ))
          ) : (
            <>
              <Link to="/login" className="sidebar-link" onClick={closeMenu}>
                Login
              </Link>
              <Link to="/register" className="sidebar-link" onClick={closeMenu}>
                Register
              </Link>
              <Link to="/search" className="sidebar-link" onClick={closeMenu}>
                Quick Search
              </Link>
            </>
          )}
        </div>

        <div className="sidebar-bottom">
          {user && (
            <button
              className="sidebar-logout"
              onClick={handleLogout}
            >
              ↪ Logout
            </button>
          )}
        </div>

      </aside>
    </>
  )
}
