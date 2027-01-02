import { useEffect, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import api, { errorLines } from '../api'
import { useAuth } from '../AuthContext'
import AuthLayout from '../components/AuthLayout'
import RoleTabs from '../components/RoleTabs'

export default function Register() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [role, setRole] = useState('student')
  const [programmes, setProgrammes] = useState([])
  const [form, setForm] = useState({
    reg_no: '', first_name: '', last_name: '', email: '',
    programme: '', password: '', confirm_password: '',
  })
  const [errors, setErrors] = useState([])
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.get('/programmes/')
      .then((res) => setProgrammes(res.data.results ?? res.data))
      .catch((err) => setErrors(errorLines(err)))
  }, [])

  function change(e) {
    setForm({ ...form, [e.target.name]: e.target.value })
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErrors([])
    setBusy(true)
    try {
      const { data } = await api.post('/auth/register/', form)
      navigate('/login', { state: { message: data.message } })
    } catch (err) {
      setErrors(errorLines(err))
    } finally {
      setBusy(false)
    }
  }

  if (user) return <Navigate to="/" replace />

  return (
    <AuthLayout>
    <div className="card">
      <RoleTabs active={role} onChange={setRole} />

      {role !== 'student' ? (
        <>
          <h2>{role === 'supervisor' ? 'Supervisor' : 'Admin'} account</h2>
          <p>
            {role === 'supervisor' ? 'Supervisor' : 'Admin'} accounts cannot be created here.
            The system administrator creates them in the admin site, then you login
            on the {role === 'supervisor' ? 'Supervisor' : 'Admin'} tab with the number you were given.
          </p>
          <Link to="/login">Go to login</Link>
        </>
      ) : (
        <>
          <h2>Student registration</h2>
          {errors.map((m, i) => (
            <p className="error" key={i}>{m}</p>
          ))}
          <form onSubmit={handleSubmit}>
            <label>Registration number</label>
            <input name="reg_no" value={form.reg_no} onChange={change}
                   placeholder="4564/T.2023" required />
            <p className="muted">
              Format: number, then /T. and the year, for example 4564/T.2023
            </p>
            <label>First name</label>
            <input name="first_name" value={form.first_name} onChange={change} required />
            <label>Last name</label>
            <input name="last_name" value={form.last_name} onChange={change} required />
            <label>Email</label>
            <input type="email" name="email" value={form.email} onChange={change} required />
            <label>Programme</label>
            <select name="programme" value={form.programme} onChange={change} required>
              <option value="">-- choose --</option>
              {programmes.map((p) => (
                <option key={p.programme_id} value={p.programme_id}>{p.name}</option>
              ))}
            </select>
            <label>Password (8+ characters, strong)</label>
            <input type="password" name="password" value={form.password} onChange={change} required />
            <label>Confirm password</label>
            <input type="password" name="confirm_password" value={form.confirm_password}
                   onChange={change} required />
            <button disabled={busy}>{busy ? 'Please wait...' : 'Create account'}</button>
          </form>
          <p>Already registered? <Link to="/login">Login</Link></p>
        </>
      )}
    </div>
    </AuthLayout>
  )
}