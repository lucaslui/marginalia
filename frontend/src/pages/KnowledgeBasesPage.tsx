// Knowledge Base manager, list view (user story 1: create a Knowledge Base; user story
// 6 covers delete, from the detail page). Papers/upload land in Task 2 of this phase.
import { type FormEvent, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { createKnowledgeBase, errorMessage, listKnowledgeBases, type KnowledgeBase } from '../lib/api'

export function KnowledgeBasesPage() {
  const [knowledgeBases, setKnowledgeBases] = useState<KnowledgeBase[] | null>(null)
  const [name, setName] = useState('')
  const [creating, setCreating] = useState(false)
  const [error, setError] = useState<string | null>(null)

  function load() {
    listKnowledgeBases()
      .then(setKnowledgeBases)
      .catch((err: unknown) => setError(errorMessage(err)))
  }

  useEffect(load, [])

  async function handleCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) return
    setCreating(true)
    setError(null)
    try {
      await createKnowledgeBase(trimmed)
      setName('')
      load()
    } catch (err) {
      setError(errorMessage(err))
    } finally {
      setCreating(false)
    }
  }

  return (
    <section>
      <h1>Knowledge Bases</h1>

      <form onSubmit={handleCreate}>
        <label className="visually-hidden" htmlFor="knowledge-base-name">
          New Knowledge Base
        </label>
        <input
          id="knowledge-base-name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          placeholder="e.g. Transformer architectures"
          required
        />
        <button type="submit" disabled={creating}>
          {creating ? 'Creating…' : 'Create'}
        </button>
      </form>

      {error && <p role="alert">{error}</p>}
      {!error && knowledgeBases === null && <p>Loading…</p>}
      {knowledgeBases?.length === 0 && <p>No Knowledge Bases yet — create one above.</p>}
      {knowledgeBases && knowledgeBases.length > 0 && (
        <ul>
          {knowledgeBases.map((knowledgeBase) => (
            <li key={knowledgeBase.id}>
              <Link to={`/knowledge-bases/${knowledgeBase.id}`}>{knowledgeBase.name}</Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
