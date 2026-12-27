export default function StatusBadge({ status }) {
  const key = String(status || '').toLowerCase().replace(/\s+/g, '-')
  return <span className={`status status-${key}`}>{status}</span>
}