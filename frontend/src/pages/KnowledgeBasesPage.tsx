// Knowledge Base manager, list view (user story 1: create a Knowledge Base; user story
// 6 covers delete, from the detail page). Papers/upload land in Task 2 of this phase.
import { BookMarked, FolderOpen } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { EmptyState } from '../components/ui/EmptyState'
import { Input } from '../components/ui/Input'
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
    <section className="flex flex-col gap-6">
      <h1 className="font-display text-3xl tracking-wide text-ink">Knowledge Bases</h1>

      <form onSubmit={handleCreate} className="flex items-end gap-2">
        <div className="flex-1">
          <label className="visually-hidden" htmlFor="knowledge-base-name">
            New Knowledge Base
          </label>
          <Input
            id="knowledge-base-name"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="e.g. Transformer architectures"
            required
          />
        </div>
        <Button type="submit" loading={creating}>
          {creating ? 'Creating…' : 'Create'}
        </Button>
      </form>

      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}
      {!error && knowledgeBases === null && <p className="text-sm text-muted">Loading…</p>}
      {knowledgeBases?.length === 0 && (
        <EmptyState icon={FolderOpen} message="No Knowledge Bases yet — create one above." />
      )}
      {knowledgeBases && knowledgeBases.length > 0 && (
        <ul className="flex flex-col gap-2">
          {knowledgeBases.map((knowledgeBase) => (
            <li key={knowledgeBase.id}>
              <Link to={`/knowledge-bases/${knowledgeBase.id}`} className="block no-underline">
                <Card className="flex items-center gap-3 transition-colors hover:bg-surface-2">
                  <BookMarked className="size-5 shrink-0 text-accent" aria-hidden />
                  <span className="font-medium text-ink">{knowledgeBase.name}</span>
                </Card>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
