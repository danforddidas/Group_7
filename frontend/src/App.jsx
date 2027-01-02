import { Route, Routes } from 'react-router-dom'
import AppLayout from './components/AppLayout'
import ProtectedRoute from './components/ProtectedRoute'
import PublicLayout from './components/PublicLayout'
import Announcements from './pages/Announcements'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'
import MostDownloaded from './pages/MostDownloaded'
import MyProject from './pages/MyProject'
import NotFound from './pages/NotFound'
import MyMarks from './pages/MyMarks'
import NotificationsPage from './pages/NotificationsPage'
import Profile from './pages/Profile'
import ProjectDetail from './pages/ProjectDetail'
import Projects from './pages/Projects'
import QuickSearchPage from './pages/QuickSearchPage'
import Register from './pages/Register'
import Settings from './pages/Settings'
import SubmitProject from './pages/SubmitProject'
import Supervised from './pages/Supervised'

export default function App() {
  return (
    <Routes>
      {/* before login */}
      <Route element={<PublicLayout />}>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
      </Route>

      {/* after login: everything below needs an account and shows the sidebar */}
      <Route element={<ProtectedRoute><AppLayout /></ProtectedRoute>}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/projects" element={<Projects />} />
        <Route path="/projects/new"
               element={<ProtectedRoute roles={['student']}><SubmitProject /></ProtectedRoute>} />
        <Route path="/projects/:id" element={<ProjectDetail />} />
        <Route path="/my-project"
               element={<ProtectedRoute roles={['student']}><MyProject /></ProtectedRoute>} />
        <Route path="/supervised"
               element={<ProtectedRoute roles={['supervisor']}><Supervised /></ProtectedRoute>} />
        <Route path="/downloads" element={<MostDownloaded />} />
        <Route path="/my-marks"
               element={<ProtectedRoute roles={['student']}><MyMarks /></ProtectedRoute>} />
        <Route path="/notifications"
               element={<ProtectedRoute roles={['student', 'supervisor']}><NotificationsPage /></ProtectedRoute>} />
        <Route path="/announcements"
               element={<ProtectedRoute roles={['student', 'supervisor', 'admin']}><Announcements /></ProtectedRoute>} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/quick-search" element={<QuickSearchPage />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}