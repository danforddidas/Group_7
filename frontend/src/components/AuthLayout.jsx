import BannerCarousel from './BannerCarousel'
import QuickSearch from './QuickSearch'

// Shared by Login and Register: moving banners on top, form on the left, quick search on the right
export default function AuthLayout({ children }) {
  return (
    <>
      <BannerCarousel />
      <div className="auth-grid">
        <div>{children}</div>
        <QuickSearch />
      </div>
    </>
  )
}