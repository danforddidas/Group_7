import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api, { errorLines } from '../api'
import { useAuth } from '../AuthContext'
import MySupervisors from '../components/MySupervisors'

const AREAS = ['Web Development', 'Mobile Apps', 'IoT', 'AI and Machine Learning',
  'Data Analytics', 'Networking', 'Cyber Security', 'Embedded Systems']

function currentYear() {
  const d = new Date()
  const start = d.getMonth() >= 8 ? d.getFullYear() : d.getFullYear() - 1
  return `${start}/${start + 1}`
}

export default function SubmitProject() {
  const navigate = useNavigate()
  const { user } = useAuth()
  const preselected = useRef(false)          // preselect only once, never fight the student
  const [existing, setExisting] = useState(null)       // the student's project, if any
  const [checking, setChecking] = useState(true)
  const [structure, setStructure] = useState([])
  const [technologies, setTechnologies] = useState([])

  const [schoolId, setSchoolId] = useState('')
  const [deptId, setDeptId] = useState('')
  const [programmeId, setProgrammeId] = useState('')
  const [title, setTitle] = useState('')
  const [area, setArea] = useState('')
  const [year, setYear] = useState(currentYear())
  const [techIds, setTechIds] = useState([])
  const [isGroup, setIsGroup] = useState(false)
  const [members, setMembers] = useState([''])
  const [files, setFiles] = useState([])               // attachments: documents, zip, pictures

  const [loadError, setLoadError] = useState('')
  const [errors, setErrors] = useState([])
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.get('/projects/mine/')
      .then((r) => setExisting(r.data))
      .catch(() => setExisting(null))
      .finally(() => setChecking(false))
    api.get('/structure/').then((r) => setStructure(r.data))
      .catch((err) => setLoadError('Could not load schools and programmes: ' + errorLines(err).join(' ')))
    api.get('/technologies/').then((r) => setTechnologies(r.data.results ?? r.data)).catch(() => {})
  }, [])

  const departments = useMemo(
    () => structure.find((s) => String(s.school_id) === schoolId)?.departments ?? [],
    [structure, schoolId]
  )
  const department = departments.find((d) => String(d.department_id) === deptId)
  const programmes = department ? department.programmes : []
  // preselect the programme the student chose at registration (they can change it)
  useEffect(() => {
    if (preselected.current || structure.length === 0) return
    const mine = user.profile?.programme_id
    for (const sc of structure) {
      for (const d of sc.departments) {
        if (d.programmes.some((p) => p.programme_id === mine)) {
          setSchoolId(String(sc.school_id))
          setDeptId(String(d.department_id))
          setProgrammeId(String(mine))
          preselected.current = true
          return
        }
      }
    }
  }, [structure, user])

  function toggleTech(id) {
    setTechIds((ids) => (ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id]))
  }

  function setMember(i, value) {
    setMembers((list) => list.map((m, idx) => (idx === i ? value : m)))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErrors([])
    setBusy(true)
    try {
      const { data } = await api.post('/projects/', {
        title, area, academic_year: year,
        programme: Number(programmeId),
        is_group: isGroup,
        member_reg_nos: isGroup ? members.map((m) => m.trim()).filter(Boolean) : [],
        technology_ids: techIds,
      })
      // upload the attachments one by one (the project already exists now)
      const failed = []
      for (const f of files) {
        try {
          const fd = new FormData()
          fd.append('title', f.name.replace(/\.[^.]+$/, '').slice(0, 150))
          fd.append('file', f)
          await api.post(`/projects/${data.project_id}/documents/`, fd)
        } catch (err) {
          failed.push(`${f.name}: ${errorLines(err).join(' ')}`)
        }
      }
      navigate(`/projects/${data.project_id}`, { state: { justSubmitted: true, failed } })
    } catch (err) {
      setErrors(errorLines(err))
    } finally {
      setBusy(false)
    }
  }

  if (checking) return <p className="muted">Loading...</p>
  if (existing) {
    return (
      <div className="card narrow-page">
        <h2>You already have a project</h2>
        <p>A student can be in only one project: <b>{existing.title}</b>.</p>
        <Link to={`/projects/${existing.project_id}`} className="btn">Open my project</Link>
      </div>
    )
  }

  return (
    <div>
      <h2 className="page-title">Submit your project</h2>
      <form className="card form-grid" onSubmit={handleSubmit}>
        {loadError && <p className="error full">{loadError}</p>}
        {errors.map((m, i) => (<p className="error full" key={i}>{m}</p>))}

        <div>
          <label>School</label>
          <select value={schoolId} required
                  onChange={(e) => { setSchoolId(e.target.value); setDeptId(''); setProgrammeId('') }}>
            <option value="">-- choose school --</option>
            {structure.map((s) => (<option key={s.school_id} value={s.school_id}>{s.name}</option>))}
          </select>
        </div>
        <div>
          <label>Department</label>
          <select value={deptId} required disabled={!schoolId}
                  onChange={(e) => { setDeptId(e.target.value); setProgrammeId('') }}>
            <option value="">-- choose department --</option>
            {departments.map((d) => (<option key={d.department_id} value={d.department_id}>{d.name}</option>))}
          </select>
          {schoolId && departments.length === 0 && (
            <p className="muted">This school has no departments yet. Ask the admin to add one.</p>
          )}
        </div>
        <div className="full">
          <label>Programme</label>
          <select value={programmeId} required disabled={!deptId} onChange={(e) => setProgrammeId(e.target.value)}>
            <option value="">-- choose programme --</option>
            {programmes.map((p) => (<option key={p.programme_id} value={p.programme_id}>{p.name}</option>))}
          </select>
          {deptId && programmes.length === 0 && (
            <p className="muted">This department has no programmes yet. Ask the admin to add one.</p>
          )}
        </div>

        <div className="full">
          <label>Project title</label>
          <input value={title} maxLength={200} required onChange={(e) => setTitle(e.target.value)} />
        </div>
        <div>
          <label>Area / topic</label>
          <input value={area} list="areas" maxLength={100} required onChange={(e) => setArea(e.target.value)} />
          <datalist id="areas">{AREAS.map((a) => (<option key={a} value={a} />))}</datalist>
        </div>
        <div>
          <label>Academic year</label>
          <input value={year} placeholder="2025/2026" required onChange={(e) => setYear(e.target.value)} />
        </div>

        <div className="full">
          <label>Technologies used</label>
          <div className="chips">
            {technologies.map((t) => (
              <button type="button" key={t.technology_id}
                      className={techIds.includes(t.technology_id) ? 'chip active' : 'chip'}
                      onClick={() => toggleTech(t.technology_id)}>
                {t.name}
              </button>
            ))}
          </div>
        </div>

        <div className="full">
          <label>Project type</label>
          <div className="choices">
            <label className={!isGroup ? 'choice active' : 'choice'}>
              <input type="radio" checked={!isGroup} onChange={() => setIsGroup(false)} /> Individual
            </label>
            <label className={isGroup ? 'choice active' : 'choice'}>
              <input type="radio" checked={isGroup} onChange={() => setIsGroup(true)} /> Group
            </label>
          </div>
        </div>

        {isGroup && (
          <div className="full">
            <label>Other group members (registration numbers)</label>
            <p className="muted">
              You are added as the leader. Every member must already be registered. Their names
              appear on the project automatically, and each member is notified that you added them.
              The group gets its own unique group number (like GRP-2026-0001).
            </p>
            {members.map((m, i) => (
              <input key={i} value={m} placeholder="e.g. 4565/T.2023" className="member-input"
                     onChange={(e) => setMember(i, e.target.value)} />
            ))}
            {members.length < 4 && (
              <button type="button" className="small alt" onClick={() => setMembers([...members, ''])}>
                + Add member
              </button>
            )}
          </div>
        )}

        <div className="full">
          <MySupervisors title="Your supervisors (assigned automatically from your school)" />
          <p className="muted">You do not choose them. Both are notified as soon as you submit.</p>
        </div>

        <div className="full">
          <label>Attachments (report, zip of source code, pictures)</label>
          <input type="file" multiple
                 accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.zip,.png,.jpg,.jpeg"
                 onChange={(e) => setFiles(Array.from(e.target.files))} />
          <p className="muted">
            Optional. Allowed: PDF, Word, PowerPoint, Excel, TXT, ZIP, PNG, JPG. Maximum 20 MB each.
            You can also add more later in the project's Documents tab.
          </p>
          {files.length > 0 && (
            <ul className="plain">
              {files.map((f) => (
                <li key={f.name + f.size}>{f.name} <span className="muted">({(f.size / 1048576).toFixed(1)} MB)</span></li>
              ))}
            </ul>
          )}
        </div>

        <div className="full">
          <button disabled={busy}>{busy ? 'Submitting...' : 'Submit project'}</button>
        </div>
      </form>
    </div>
  )
}