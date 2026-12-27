import { useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import api, { errorLines } from '../api'
import Pagination from '../components/Pagination'
import ProjectCard from '../components/ProjectCard'
import SearchBox from '../components/SearchBox'

export default function Projects() {
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState({ count: 0, results: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [technologies, setTechnologies] = useState([])
  const [supervisors, setSupervisors] = useState([])
  const [structure, setStructure] = useState([])

  const query = params.toString()
  const page = Number(params.get('page') || 1)

  // drop-down choices
  useEffect(() => {
    api.get('/technologies/').then((r) => setTechnologies(r.data.results ?? r.data)).catch(() => {})
    api.get('/supervisors/').then((r) => setSupervisors(r.data.results ?? r.data)).catch(() => {})
    api.get('/structure/').then((r) => setStructure(r.data)).catch(() => {})
  }, [])

  const courses = useMemo(
    () => structure.flatMap((s) => s.departments.flatMap((d) => d.programmes.flatMap((p) => p.courses))),
    [structure]
  )

  // the results
  useEffect(() => {
    setLoading(true)
    setError('')
    api.get('/projects/', { params: Object.fromEntries(new URLSearchParams(query)) })
      .then((res) => setData(res.data))
      .catch((err) => setError(errorLines(err).join(' ')))
      .finally(() => setLoading(false))
  }, [query])

  function setParam(key, value) {
    const next = new URLSearchParams(params)
    if (value === '' || value === null) next.delete(key)
    else next.set(key, value)
    if (key !== 'page') next.delete('page')
    setParams(next)
  }

  function clearAll() {
    setParams(new URLSearchParams())
  }

  const hasFilters = query.replace(/page=\d+/, '') !== ''

  return (
    <div>
      <h2 className="page-title">Search projects</h2>
      <div className="card">
        <SearchBox key={params.get('search') || ''} initial={params.get('search') || ''}
                   onSearch={(v) => setParam('search', v)} />

        <div className="filters">
          <select value={params.get('technology') || ''} onChange={(e) => setParam('technology', e.target.value)}>
            <option value="">All technologies</option>
            {technologies.map((t) => (<option key={t.technology_id} value={t.name}>{t.name}</option>))}
          </select>
          <select value={params.get('course') || ''} onChange={(e) => setParam('course', e.target.value)}>
            <option value="">All courses</option>
            {courses.map((c) => (<option key={c.course_id} value={c.course_id}>{c.code} {c.title}</option>))}
          </select>
          <select value={params.get('supervisor') || ''} onChange={(e) => setParam('supervisor', e.target.value)}>
            <option value="">All supervisors</option>
            {supervisors.map((s) => (<option key={s.supervisor_id} value={s.supervisor_id}>{s.full_name}</option>))}
          </select>
          <input value={params.get('academic_year') || ''} placeholder="Year e.g. 2025/2026"
                 onChange={(e) => setParam('academic_year', e.target.value)} />
          <select value={params.get('status') || ''} onChange={(e) => setParam('status', e.target.value)}>
            <option value="">Any status</option>
            <option value="Ongoing">Ongoing</option>
            <option value="Approved">Approved</option>
            <option value="Rejected">Rejected</option>
          </select>
          <select value={params.get('is_group') || ''} onChange={(e) => setParam('is_group', e.target.value)}>
            <option value="">Individual and group</option>
            <option value="false">Individual only</option>
            <option value="true">Group only</option>
          </select>
          {hasFilters && <button type="button" className="small alt" onClick={clearAll}>Clear</button>}
        </div>
      </div>

      <div className="spacer" />
      {error && <p className="error">{error}</p>}
      {loading && <p className="muted">Searching...</p>}
      {!loading && !error && (
        <p className="muted">{data.count} project{data.count === 1 ? '' : 's'} found</p>
      )}
      {data.results.map((p) => (<div className="card tight" key={p.project_id}><ProjectCard project={p} /></div>))}
      <Pagination page={page} count={data.count} onChange={(n) => setParam('page', String(n))} />
    </div>
  )
}