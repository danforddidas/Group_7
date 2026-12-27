import { useAuth } from '../AuthContext'

export default function Home() {
  const { user } = useAuth()
  return (
    <div className="card">
      <h2>Student Project Repository</h2>
      {user ? (
        <p>Welcome, <b>{user.full_name}</b>. You are logged in as a <b>{user.role}</b>.</p>
      ) : (
        <p>Please login or register to search and submit projects.</p>
      )}
    </div>
  )
}