// "Danny Daud" -> "DD" (first letter of first name + first letter of last name)
// Titles such as Dr. or Mr. are skipped, so "Dr. Sam Mushi" gives "SM".
const TITLES = /^(dr|mr|mrs|ms|miss|prof|eng|sir|rev)\.?$/i

export function initials(name) {
  let parts = String(name || '').trim().split(/\s+/).filter(Boolean)
  const real = parts.filter((p) => !TITLES.test(p))
  if (real.length > 0) parts = real
  if (parts.length === 0) return '?'
  if (parts.length === 1) return parts[0][0].toUpperCase()
  return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
}