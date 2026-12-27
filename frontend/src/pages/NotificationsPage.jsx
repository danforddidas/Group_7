import { useAuth } from '../AuthContext'
import Notifications from './Notifications'
import StudentUpdates from './StudentUpdates'

export default function NotificationsPage() {
  const { user } = useAuth()
  return user.role === 'student' ? <StudentUpdates /> : <Notifications />
}