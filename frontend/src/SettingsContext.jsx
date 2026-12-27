import { createContext, useContext, useEffect, useState } from 'react'
import { DICT } from './i18n'

const SettingsContext = createContext(null)

function read(key, fallback) {
  try { return localStorage.getItem(key) || fallback } catch { return fallback }
}

export function SettingsProvider({ children }) {
  const [theme, setTheme] = useState(() => read('theme', 'light')) // device | light | dark
  const [lang, setLang] = useState(() => read('lang', 'en'))       // en | sw

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const apply = () => {
      const dark = theme === 'dark' || (theme === 'device' && media.matches)
      document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    }
    apply()
    try { localStorage.setItem('theme', theme) } catch { /* ignore */ }
    if (theme !== 'device') return
    media.addEventListener('change', apply)
    return () => media.removeEventListener('change', apply)
  }, [theme])

  useEffect(() => {
    document.documentElement.lang = lang
    try { localStorage.setItem('lang', lang) } catch { /* ignore */ }
  }, [lang])

  const t = (key) => (DICT[lang] && DICT[lang][key]) || DICT.en[key] || key

  return (
    <SettingsContext.Provider value={{ theme, setTheme, lang, setLang, t }}>
      {children}
    </SettingsContext.Provider>
  )
}

export function useSettings() {
  return useContext(SettingsContext)
}