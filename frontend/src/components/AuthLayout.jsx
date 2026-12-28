import BannerCarousel from './BannerCarousel'
import QuickSearch from './QuickSearch'

// Shared by Login and Register:
// moving banners (and quick search) on the LEFT, login/register form on the RIGHT
export default function AuthLayout({ children }) {
  return (
    <div className="auth-split">
      <div className="auth-banner"><BannerCarousel tall /></div>
      <div className="auth-form">{children}</div>
      <div className="auth-quick"><QuickSearch /></div>
    </div>
  )
}