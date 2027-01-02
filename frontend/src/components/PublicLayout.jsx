import { Link, Outlet } from 'react-router-dom'
import { useSettings } from '../SettingsContext'
import { useAuth } from '../AuthContext'
import logo from '../assets/aru-logo.jpg'

// Header for the pages people see before login (login and register)
export default function PublicLayout() {
  const { t } = useSettings()
  const { user, logout } = useAuth()
  return (
    <>
      <header className="public-bar">
        <Link to="/login" className="brand">
          <img src={logo} alt="Ardhi University" className="logo" />
          <span className="brand-text">Student Project Repository</span>
        </Link>
        <nav>
          <Link to="/projects">Projects</Link>
          {user ? (
            <>
              <Link to="/">Dashboard</Link>
              <button type="button" className="small" onClick={logout}>{t('nav.logout')}</button>
            </>
          ) : (
            <>
              <Link to="/login">{t('nav.login')}</Link>
              <Link to="/register">{t('nav.register')}</Link>
            </>
          )}
        </nav>
      </header>
      <main className="container">
        <Outlet />
      </main>
    </>
  )
}