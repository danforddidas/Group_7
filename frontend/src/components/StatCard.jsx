export default function StatCard({ label, value, color = 'blue', hint }) {
  return (
    <div className={`stat stat-${color}`}>
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
      {hint && <div className="stat-hint">{hint}</div>}
    </div>
  )
}