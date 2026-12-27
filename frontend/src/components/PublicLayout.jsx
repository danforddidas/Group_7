import { Link, Outlet } from 'react-router-dom'
import { useSettings } from '../SettingsContext'
import logo from '../assets/aru-logo.jpg'

// Header for the pages people see before login (login and register)
export default function PublicLayout() {
  const { t } = useSettings()
  return (
    <>
      <header className="public-bar">
        <Link to="/login" className="brand">
          <img src={logo} alt="Ardhi University" className="logo" />
          <span className="brand-text">Student Project Repository</span>
        </Link>
        <nav>
          <Link to="/login">{t('nav.login')}</Link>
          <Link to="/register">{t('nav.register')}</Link>
        </nav>
      </header>
      <main className="container">
        <Outlet />
      </main>
    </>
  )
}