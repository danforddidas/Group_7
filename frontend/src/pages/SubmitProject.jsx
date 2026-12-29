import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import api, { errorLines } from '../api'

const AREAS = ['Web Development', 'Mobile Apps', 'IoT', 'AI and Machine Learning',
  'Data Analytics', 'Networking', 'Cyber Security', 'Embedded Systems']

function currentYear() {
  const d = new Date()
  const start = d.getMonth() >= 8 ? d.getFullYear() : d.getFullYear() - 1
  return `${start}/${start + 1}`
}

export default function SubmitProject() {
  const navigate = useNavigate()
  const [existing, setExisting] = useState(null)       // the student's project, if any
  const [checking, setChecking] = useState(true)
  const [structure, setStructure] = useState([])
  const [technologies, setTechnologies] = useState([])
  const [supervisors, setSupervisors] = useState([])

  const [schoolId, setSchoolId] = useState('')
  const [deptId, setDeptId] = useState('')
  const [courseId, setCourseId] = useState('')
  const [title, setTitle] = useState('')
  const [area, setArea] = useState('')
  const [year, setYear] = useState(currentYear())
  const [techIds, setTechIds] = useState([])
  const [isGroup, setIsGroup] = useState(false)
  const [members, setMembers] = useState([''])
  const [sup1, setSup1] = useState('')
  const [sup2, setSup2] = useState('')
  const [allSupervisors, setAllSupervisors] = useState(false)
  const [files, setFiles] = useState([])               // attachments: documents, zip, pictures

  const [errors, setErrors] = useState([])
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.get('/projects/mine/')
      .then((r) => setExisting(r.data))
      .catch(() => setExisting(null))
      .finally(() => setChecking(false))
    api.get('/structure/').then((r) => setStructure(r.data)).catch(() => {})
    api.get('/technologies/').then((r) => setTechnologies(r.data.results ?? r.data)).catch(() => {})
    api.get('/supervisors/').then((r) => setSupervisors(r.data.results ?? r.data)).catch(() => {})
  }, [])

  const departments = useMemo(
    () => structure.find((s) => String(s.school_id) === schoolId)?.departments ?? [],
    [structure, schoolId]
  )
  const department = departments.find((d) => String(d.department_id) === deptId)
  const courses = useMemo(
    () => (department ? department.programmes.flatMap((p) => p.courses) : []),
    [department]
  )
  const visibleSupervisors = useMemo(() => {
    if (allSupervisors || !department) return supervisors
    const same = supervisors.filter((s) => s.department === department.name)
    return same.length ? same : supervisors
  }, [supervisors, department, allSupervisors])

  function toggleTech(id) {
    setTechIds((ids) => (ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id]))
  }

  function setMember(i, value) {
    setMembers((list) => list.map((m, idx) => (idx === i ? value : m)))
  }

  async function handleSubmit(e) {
    e.preventDefault()
    setErrors([])
    if (sup1 && sup1 === sup2) {
      setErrors(['Choose two different supervisors.'])
      return
    }
    setBusy(true)
    try {
      const { data } = await api.post('/projects/', {
        title, area, academic_year: year,
        course: Number(courseId),
        is_group: isGroup,
        member_reg_nos: isGroup ? members.map((m) => m.trim()).filter(Boolean) : [],
        supervisor_ids: [sup1, sup2].filter(Boolean).map(Number),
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
        {errors.map((m, i) => (<p className="error full" key={i}>{m}</p>))}

        <div>
          <label>School</label>
          <select value={schoolId} required
                  onChange={(e) => { setSchoolId(e.target.value); setDeptId(''); setCourseId('') }}>
            <option value="">-- choose school --</option>
            {structure.map((s) => (<option key={s.school_id} value={s.school_id}>{s.name}</option>))}
          </select>
        </div>
        <div>
          <label>Department</label>
          <select value={deptId} required disabled={!schoolId}
                  onChange={(e) => { setDeptId(e.target.value); setCourseId('') }}>
            <option value="">-- choose department --</option>
            {departments.map((d) => (<option key={d.department_id} value={d.department_id}>{d.name}</option>))}
          </select>
        </div>
        <div className="full">
          <label>Course</label>
          <select value={courseId} required disabled={!deptId} onChange={(e) => setCourseId(e.target.value)}>
            <option value="">-- choose course --</option>
            {courses.map((c) => (<option key={c.course_id} value={c.course_id}>{c.code} {c.title}</option>))}
          </select>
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
              appear on the project automatically.
            </p>
            {members.map((m, i) => (
              <input key={i} value={m} placeholder="e.g. 2022-04-00102" className="member-input"
                     onChange={(e) => setMember(i, e.target.value)} />
            ))}
            {members.length < 4 && (
              <button type="button" className="small alt" onClick={() => setMembers([...members, ''])}>
                + Add member
              </button>
            )}
          </div>
        )}

        <div>
          <label>Supervisor 1</label>
          <select value={sup1} required onChange={(e) => setSup1(e.target.value)}>
            <option value="">-- choose --</option>
            {visibleSupervisors.map((s) => (
              <option key={s.supervisor_id} value={s.supervisor_id}>{s.full_name} ({s.department})</option>
            ))}
          </select>
        </div>
        <div>
          <label>Supervisor 2</label>
          <select value={sup2} onChange={(e) => setSup2(e.target.value)}>
            <option value="">-- choose --</option>
            {visibleSupervisors.map((s) => (
              <option key={s.supervisor_id} value={s.supervisor_id}>{s.full_name} ({s.department})</option>
            ))}
          </select>
        </div>
        <div className="full">
          <label className="inline">
            <input type="checkbox" checked={allSupervisors} onChange={(e) => setAllSupervisors(e.target.checked)} />
            {' '}Show supervisors from all departments
          </label>
          <p className="muted">Both supervisors are notified as soon as you submit.</p>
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