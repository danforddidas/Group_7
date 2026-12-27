export const ROLES = [
  { key: 'student', label: 'Student', idLabel: 'Registration number', placeholder: '2022-04-00101' },
  { key: 'supervisor', label: 'Supervisor', idLabel: 'Staff number', placeholder: 'STAFF-001' },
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