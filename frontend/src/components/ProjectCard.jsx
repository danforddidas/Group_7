import { Link } from 'react-router-dom'
import StatusBadge from './StatusBadge'

export default function ProjectCard({ project: p }) {
  return (
    <div className="project-card">
      <div className="pc-head">
        <Link to={`/projects/${p.project_id}`} className="pc-title">{p.title}</Link>
        <StatusBadge status={p.status} />
      </div>
      <div className="muted">
        {p.area} &middot; {p.academic_year} &middot; {p.course_code} {p.course_title}
        &middot; {p.is_group ? `Group (${p.member_count})` : 'Individual'}
      </div>
      <div>
        {p.technologies.map((t) => (<span className="tag" key={t}>{t}</span>))}
      </div>
      {p.supervisors.length > 0 && (
        <div className="muted">Supervisors: {p.supervisors.join(', ')}</div>
      )}
    </div>
  )
}