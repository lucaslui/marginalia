import { useEffect, useState } from 'react'
import { errorMessage, getHealth, type Health } from './lib/api'

function App() {
  const [health, setHealth] = useState<Health | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    getHealth()
      .then(setHealth)
      .catch((err: unknown) => setError(errorMessage(err)))
  }, [])

  return (
    <main>
      <h1>Marginalia</h1>
      {error && <p role="alert">{error}</p>}
      {!error && !health && <p>Checking API status…</p>}
      {health && (
        <ul>
          <li>API: {health.status}</li>
          <li>Postgres: {health.postgres ? 'ok' : 'down'}</li>
          <li>Qdrant: {health.qdrant ? 'ok' : 'down'}</li>
        </ul>
      )}
    </main>
  )
}

export default App
