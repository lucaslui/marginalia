// Knowledge Base detail view. Delete requires an explicit confirmation step (user
// story 6). Task 2 of this phase adds Paper upload/listing here.
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import {
  deleteKnowledgeBase,
  errorMessage,
  getKnowledgeBase,
  type KnowledgeBase,
} from '../lib/api'

export function KnowledgeBaseDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [knowledgeBase, setKnowledgeBase] = useState<KnowledgeBase | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    if (!id) return
    getKnowledgeBase(id)
      .then(setKnowledgeBase)
      .catch((err: unknown) => setError(errorMessage(err)))
  }, [id])

  async function handleDelete() {
    if (!id) return
    setDeleting(true)
    try {
      await deleteKnowledgeBase(id)
      navigate('/')
    } catch (err) {
      setError(errorMessage(err))
      setDeleting(false)
      setConfirmingDelete(false)
    }
  }

  return (
    <section>
      <p>
        <Link to="/">← Back to Knowledge Bases</Link>
      </p>

      {error && <p role="alert">{error}</p>}
      {!error && !knowledgeBase && <p>Loading…</p>}

      {knowledgeBase && (
        <>
          <h1>{knowledgeBase.name}</h1>
          <p>Created {new Date(knowledgeBase.created_at).toLocaleString()}</p>
          <button type="button" onClick={() => setConfirmingDelete(true)}>
            Delete Knowledge Base
          </button>
        </>
      )}

      <ConfirmDialog
        open={confirmingDelete}
        title="Delete Knowledge Base"
        message={`Delete "${knowledgeBase?.name ?? ''}" and everything in it? This cannot be undone.`}
        confirmLabel={deleting ? 'Deleting…' : 'Delete'}
        busy={deleting}
        onCancel={() => setConfirmingDelete(false)}
        onConfirm={handleDelete}
      />
    </section>
  )
}
