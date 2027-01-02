import api from './api'

export const seenKey = (user) => `seen_updates_${user.reg_no}`

export function readSeen(user) {
  try { return Number(localStorage.getItem(seenKey(user)) || 0) } catch { return 0 }
}

export function markAllSeen(user) {
  try { localStorage.setItem(seenKey(user), String(Date.now())) } catch { /* ignore */ }
}

// The student's project and its progress (milestones, submissions, marks)
export async function loadStudentData() {
  try {
    const mine = await api.get('/projects/mine/')
    const prog = await api.get(`/projects/${mine.data.project_id}/progress/`)
    return { project: mine.data, progress: prog.data }
  } catch {
    return { project: null, progress: null }
  }
}

// Messages stored in the database: "you were added to group ...", new announcements
export async function loadStudentNotes() {
  try {
    return (await api.get('/student/notifications/')).data
  } catch {
    return []
  }
}

// Turn the progress data into a list of updates: new marks and deadline reminders
export function buildUpdates(progress, user, seen = readSeen(user)) {
  if (!progress) return []
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const items = []

  progress.milestones.forEach((m) => {
    const sub = m.latest_submission
    if (sub) {
      sub.assessments.forEach((a) => {
        items.push({
          id: `mark-${a.assessment_id}`, kind: 'mark', when: a.assessed_at,
          isNew: new Date(a.assessed_at).getTime() > seen,
          text: `${a.assessor_name} gave you ${a.marks}/100 for "${m.title}"`,
          note: a.feedback,
        })
      })
    } else {
      const days = Math.round((new Date(m.due_date) - today) / 86400000)
      if (days < 0) {
        items.push({ id: `late-${m.milestone_id}`, kind: 'overdue', when: null, isNew: false,
          text: `"${m.title}" was due on ${m.due_date} and you have not submitted it` })
      } else if (days <= 7) {
        items.push({ id: `due-${m.milestone_id}`, kind: 'due', when: null, isNew: false,
          text: `"${m.title}" is due in ${days} day(s) (${m.due_date})` })
      }
    }
  })

  items.sort((a, b) => (b.when || '').localeCompare(a.when || ''))
  return items
}

export function countNew(items) {
  return items.filter((i) => i.isNew).length
}