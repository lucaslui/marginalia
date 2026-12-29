// Small status line proving the Phase 0 stack (API/Postgres/Qdrant) is still wired
// together, kept visible now that the home page is a real feature (Knowledge Bases).
import { useEffect, useState } from 'react'
import { errorMessage, getHealth, type Health } from '../lib/api'

export function ApiStatus() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch((err: unknown) => setError(errorMessage(err)))
  }, [])

  if (error) return <span role="alert">{error}</span>
  if (!health) return <span>Checking API…</span>
  return (
    <span>
      API {health.status} · Postgres {health.postgres ? 'ok' : 'down'} · Qdrant{' '}
      {health.qdrant ? 'ok' : 'down'}
    </span>
  )
}
