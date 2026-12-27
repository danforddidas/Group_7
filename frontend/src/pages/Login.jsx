import { useState } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../AuthContext'
import { errorLines } from '../api'
import AuthLayout from '../components/AuthLayout'
import RoleTabs, { ROLES } from '../components/RoleTabs'

export default function Login() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [role, setRole] = useState('student')
  const [regNo, setRegNo] = useState('')
  const [password, setPassword] = useState('')
  const [errors, setErrors] = useState([])
  const [busy, setBusy] = useState(false)

  const current = ROLES.find((r) => r.key === role)

  function changeRole(key) {
    setRole(key)
    setErrors([])
    setRegNo('')
    setPassword('')
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErrors([])
    setBusy(true)
    try {
      // the account must match the tab that was chosen
      await login(regNo.trim(), password, role)
      navigate('/')
    } catch (err) {
      setErrors(err.userMessage ? [err.userMessage] : errorLines(err))
    } finally {
      setBusy(false)
    }
  }

  if (user) return <Navigate to="/" replace />

  return (
    <AuthLayout>
    <div className="card">
      <RoleTabs active={role} onChange={changeRole} />
      <h2>{current.label} login</h2>
      {location.state?.message && <p className="ok">{location.state.message}</p>}
      {errors.map((m, i) => (
        <p className="error" key={i}>{m}</p>
      ))}
      <form onSubmit={handleSubmit}>
        <label>{current.idLabel}</label>
        <input value={regNo} onChange={(e) => setRegNo(e.target.value)}
               placeholder={current.placeholder} required />
        <label>Password</label>
        <input type="password" value={password}
               onChange={(e) => setPassword(e.target.value)} required />
        <button disabled={busy}>{busy ? 'Please wait...' : `Login as ${current.label}`}</button>
      </form>
      {role === 'student' ? (
        <p>No account? <Link to="/register">Register here</Link></p>
      ) : (
        <p className="muted">
          {current.label} accounts are created by the system administrator.
        </p>
      )}
    </div>
    </AuthLayout>
  )
}