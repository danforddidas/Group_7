export const ROLES = [
  { key: 'student', label: 'Student', idLabel: 'Registration number', placeholder: '4564/T.2023' },
  { key: 'supervisor', label: 'Supervisor', idLabel: 'Staff number', placeholder: `0001/${new Date().getFullYear()}` },
  { key: 'admin', label: 'Admin', idLabel: 'Admin ID', placeholder: 'ADMIN-001' },
]

export default function RoleTabs({ active, onChange }) {
  return (
    <div className="tabs">
      {ROLES.map((r) => (
        <button key={r.key} type="button"
                className={r.key === active ? 'tab active' : 'tab'}
                onClick={() => onChange(r.key)}>
          {r.label}
        </button>
      ))}
    </div>
  )
}