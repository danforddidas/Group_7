import { useAuth } from '../AuthContext'
import { initials } from '../initials'

export default function Profile() {
  const { user } = useAuth()
  const p = user.profile || {}
  const rows = [
    ['Full name', user.full_name],
    [user.role === 'student' ? 'Registration number' : user.role === 'supervisor' ? 'Staff number' : 'Admin ID', user.reg_no],
    ['Email', user.email],
    ['Role', user.role],
    ...(p.programme ? [['Programme', p.programme]] : []),
    ...(p.department ? [['Department', p.department]] : []),
  ]

  return (
    <div className="card">
      <div className="profile-head">
        <span className="avatar big">{initials(user.full_name)}</span>
        <div>
          <h2>{user.full_name}</h2>
          <span className="muted">{user.role}</span>
        </div>
      </div>
      <table className="info">
        <tbody>
          {rows.map(([k, v]) => (
            <tr key={k}><th>{k}</th><td>{v}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}