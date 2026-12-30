// Small status line proving the Phase 0 stack (API/Postgres/Qdrant) is still wired
// together, kept visible now that the home page is a real feature (Knowledge Bases).
// Deliberately quiet in the app shell — a small dot/badge, not a headline element.
import { useEffect, useState } from 'react'
import { errorMessage, getHealth, type Health } from '../lib/api'
import { cn } from '../lib/cn'

type DotTone = 'success' | 'warning' | 'danger' | 'muted'

const dotClasses: Record<DotTone, string> = {
  success: 'bg-success',
  warning: 'bg-warning',
  danger: 'bg-danger',
  muted: 'bg-muted',
}

function Dot({ tone }: { tone: DotTone }) {
  return <span className={cn('inline-block size-2 rounded-full', dotClasses[tone])} aria-hidden />
}

export function ApiStatus() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch((err: unknown) => setError(errorMessage(err)))
  }, [])

  if (error) {
    return (
      <span role="alert" className="inline-flex items-center gap-1.5 text-xs text-danger">
        <Dot tone="danger" />
        {error}
      </span>
    )
  }

  if (!health) {
    return (
      <span className="inline-flex items-center gap-1.5 text-xs text-muted">
        <Dot tone="muted" />
        Checking API…
      </span>
    )
  }

  const tone: DotTone = health.status === 'ok' ? 'success' : 'warning'
  return (
    <span className="inline-flex items-center gap-1.5 text-xs text-muted" title="Phase 0 health check">
      <Dot tone={tone} />
      API {health.status} · Postgres {health.postgres ? 'ok' : 'down'} · Qdrant{' '}
      {health.qdrant ? 'ok' : 'down'}
    </span>
  )
}
