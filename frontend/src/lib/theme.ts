// Manual light/dark override on top of the default `prefers-color-scheme` behavior.
// Three logical states: unset (follow system — the default, no `data-theme` attribute
// at all), `"light"` (force light) and `"dark"` (force dark). The toggle button only
// ever writes `"light"`/`"dark"`; nothing currently re-clears the attribute, matching
// the simple two-state toggle asked for (no three-way "system/light/dark" menu).
const STORAGE_KEY = 'marginalia-theme'

export type ThemeOverride = 'light' | 'dark'

export function getStoredThemeOverride(): ThemeOverride | null {
  try {
    const value = localStorage.getItem(STORAGE_KEY)
    return value === 'light' || value === 'dark' ? value : null
  } catch {
    return null
  }
}

function prefersDark(): boolean {
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-color-scheme: dark)').matches
}

export function getEffectiveTheme(): ThemeOverride {
  return getStoredThemeOverride() ?? (prefersDark() ? 'dark' : 'light')
}

export function applyThemeOverride(theme: ThemeOverride): void {
  document.documentElement.setAttribute('data-theme', theme)
  try {
    localStorage.setItem(STORAGE_KEY, theme)
  } catch {
    // localStorage unavailable (e.g. privacy mode) — the override still applies for
    // this page load via the `data-theme` attribute, it just won't persist.
  }
}
