import { NavLink } from 'react-router-dom'
import { useAuth } from '../AuthContext'
import { useSettings } from '../SettingsContext'
import { initials } from '../initials'
import logo from '../assets/aru-logo.jpg'

const ADMIN_SITE = (import.meta.env.VITE_API_URL || 'http://localhost:8000/api')
  .replace(/\/api\/?$/, '') + '/admin/'

export default function Sidebar({ open, unread, announceUnread = 0, onLogout }) {
  const { user } = useAuth()
  const { t } = useSettings()
  const link = ({ isActive }) => (isActive ? 'side-link active' : 'side-link')

  return (
    <aside className={open ? 'sidebar open' : 'sidebar'}>
      <div className="side-brand">
        <img src={logo} alt="ARU" className="logo" />
        <div>
          <b>SPR</b>
          <span>Ardhi University</span>
        </div>
      </div>

      <div className="side-user">
        <span className="avatar">{initials(user.full_name)}</span>
        <div>
          <b>{user.full_name}</b>
          <small>{user.role}</small>
        </div>
      </div>

      <p className="side-title">{t('nav.menu')}</p>
      <NavLink to="/" end className={link}><i>&#127968;</i>{t('nav.dashboard')}</NavLink>
      <NavLink to="/projects" end className={link}><i>&#128269;</i>{t('nav.projects')}</NavLink>
      {user.role === 'student' && (
        <>
          <NavLink to="/projects/new" className={link}><i>&#10133;</i>{t('nav.submit')}</NavLink>
          <NavLink to="/my-project" className={link}><i>&#128193;</i>{t('nav.myProject')}</NavLink>
          <NavLink to="/my-marks" className={link}><i>&#127891;</i>{t('nav.myMarks')}</NavLink>
        </>
      )}
      {user.role === 'supervisor' && (
        <NavLink to="/supervised" className={link}><i>&#128101;</i>{t('nav.supervised')}</NavLink>
      )}
      <NavLink to="/announcements" className={link}>
        <i>&#128227;</i>{t('nav.announcements')}
        {announceUnread > 0 && <span className="badge">{announceUnread}</span>}
      </NavLink>
      <NavLink to="/downloads" className={link}><i>&#11015;</i>{t('nav.downloads')}</NavLink>

      <p className="side-title">{t('nav.account')}</p>
      <NavLink to="/profile" className={link}><i>&#128100;</i>{t('nav.profile')}</NavLink>
      {user.role !== 'admin' && (
        <NavLink to="/notifications" className={link}>
          <i>&#128276;</i>{t('nav.notifications')}
          {unread > 0 && <span className="badge">{unread}</span>}
        </NavLink>
      )}
      <NavLink to="/quick-search" className={link}><i>&#9889;</i>{t('nav.quick')}</NavLink>
      <NavLink to="/settings" className={link}><i>&#9881;</i>{t('nav.settings')}</NavLink>
      {user.role === 'admin' && (
        <a className="side-link" href={ADMIN_SITE} target="_blank" rel="noreferrer">
          <i>&#128736;</i>{t('nav.adminSite')}
        </a>
      )}

      <button type="button" className="side-logout" onClick={onLogout}>
        {t('nav.logout')}
      </button>
    </aside>
  )
}