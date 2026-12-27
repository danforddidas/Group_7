import { useAuth } from '../AuthContext'

export default function Profile() {
  const { user } = useAuth()

  if (!user) return null

  return (
    <div className="card narrow-page">
      <h2 className="page-title">My profile</h2>

      <div className="profile-header">
        <div className="avatar large">
          {user.full_name?.charAt(0)?.toUpperCase() || 'U'}
        </div>

        <div>
          <h3>{user.full_name}</h3>
          <p className="muted">{user.role}</p>
        </div>
      </div>

      <dl className="profile-details">
        <dt>Registration number</dt>
        <dd>{user.reg_no}</dd>

        <dt>Email</dt>
        <dd>{user.email}</dd>

        <dt>Role</dt>
        <dd>{user.role}</dd>

        {user.profile?.programme && (
          <>
            <dt>Programme</dt>
            <dd>{user.profile.programme}</dd>
          </>
        )}

        {user.profile?.department && (
          <>
            <dt>Department</dt>
            <dd>{user.profile.department}</dd>
          </>
        )}
      </dl>
    </div>
  )
}