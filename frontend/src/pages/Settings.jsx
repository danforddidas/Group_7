import { useSettings } from '../SettingsContext'

export default function Settings() {
  const { theme, setTheme, lang, setLang, t } = useSettings()
  const themes = [
    ['device', t('settings.device')],
    ['light', t('settings.light')],
    ['dark', t('settings.dark')],
  ]

  return (
    <div className="card narrow-page">
      <h2>{t('settings.title')}</h2>

      <h4>{t('settings.theme')}</h4>
      <div className="choices">
        {themes.map(([key, label]) => (
          <label key={key} className={theme === key ? 'choice active' : 'choice'}>
            <input type="radio" name="theme" checked={theme === key} onChange={() => setTheme(key)} />
            {label}
          </label>
        ))}
      </div>

      <h4>{t('settings.language')}</h4>
      <div className="choices">
        <label className={lang === 'en' ? 'choice active' : 'choice'}>
          <input type="radio" name="lang" checked={lang === 'en'} onChange={() => setLang('en')} />
          English
        </label>
        <label className={lang === 'sw' ? 'choice active' : 'choice'}>
          <input type="radio" name="lang" checked={lang === 'sw'} onChange={() => setLang('sw')} />
          Kiswahili
        </label>
      </div>

      <p className="muted">{t('settings.saved')}</p>
    </div>
  )
}