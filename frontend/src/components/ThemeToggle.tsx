// Manual light/dark override button for the app shell header. Clicking flips the
// *currently effective* theme and persists the explicit choice; before the user's
// first click there's no stored preference and the app simply follows system
// preference, same as it did before this existed.
import { Moon, Sun } from 'lucide-react'
import { useEffect, useState } from 'react'
import { applyThemeOverride, getEffectiveTheme } from '../lib/theme'

export function ThemeToggle() {
  const [theme, setTheme] = useState(getEffectiveTheme)

  useEffect(() => {
    if (typeof window.matchMedia !== 'function') return
    // Keep the icon in sync with system preference changes for as long as the user
    // hasn't made an explicit choice yet.
    const media = window.matchMedia('(prefers-color-scheme: dark)')
    const handleChange = () => setTheme(getEffectiveTheme())
    media.addEventListener('change', handleChange)
    return () => media.removeEventListener('change', handleChange)
  }, [])

  function toggle() {
    const next = theme === 'dark' ? 'light' : 'dark'
    applyThemeOverride(next)
    setTheme(next)
  }

  return (
    <button
      type="button"
      onClick={toggle}
      aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
      title={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
      className="inline-flex size-8 items-center justify-center rounded-md border border-line text-ink-2 transition-colors hover:bg-surface-2 hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 focus-visible:ring-offset-canvas"
    >
      {theme === 'dark' ? <Sun className="size-4" aria-hidden /> : <Moon className="size-4" aria-hidden />}
    </button>
  )
}
