// Knowledge Base detail view. Delete requires an explicit confirmation step (user
// story 6). Paper upload (user stories 2/3) and the Papers list (user story 5,
// minimally — status and error only, not live progress) live here too.
import { type FormEvent, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import {
  deleteKnowledgeBase,
  errorMessage,
  getKnowledgeBase,
  listPapers,
  uploadPaper,
  type KnowledgeBase,
  type Paper,
} from '../lib/api'

export function KnowledgeBaseDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [knowledgeBase, setKnowledgeBase] = useState<KnowledgeBase | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [confirmingDelete, setConfirmingDelete] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const [papers, setPapers] = useState<Paper[] | null>(null)
  const [papersError, setPapersError] = useState<string | null>(null)
  const [file, setFile] = useState<File | null>(null)
  const [copyrightConfirmed, setCopyrightConfirmed] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    getKnowledgeBase(id)
      .then(setKnowledgeBase)
      .catch((err: unknown) => setError(errorMessage(err)))
  }, [id])

  function loadPapers(knowledgeBaseId: string) {
    listPapers(knowledgeBaseId)
      .then(setPapers)
      .catch((err: unknown) => setPapersError(errorMessage(err)))
  }

  useEffect(() => {
    if (!id) return
    loadPapers(id)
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

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!id || !file || !copyrightConfirmed) return
    setUploading(true)
    setUploadError(null)
    try {
      await uploadPaper(id, file, copyrightConfirmed)
      setFile(null)
      setCopyrightConfirmed(false)
      event.currentTarget.reset()
      loadPapers(id)
    } catch (err) {
      setUploadError(errorMessage(err))
    } finally {
      setUploading(false)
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

          <h2>Upload a Paper</h2>
          <form onSubmit={handleUpload}>
            <p>
              <label htmlFor="paper-file">PDF file</label>
              <br />
              <input
                id="paper-file"
                type="file"
                accept="application/pdf,.pdf"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                required
              />
            </p>
            <p>
              <label htmlFor="copyright-confirmed">
                <input
                  id="copyright-confirmed"
                  type="checkbox"
                  checked={copyrightConfirmed}
                  onChange={(event) => setCopyrightConfirmed(event.target.checked)}
                />{' '}
                I have the right to process this document (open license, fair use, or my
                own authorization)
              </label>
            </p>
            {uploadError && <p role="alert">{uploadError}</p>}
            <button type="submit" disabled={!file || !copyrightConfirmed || uploading}>
              {uploading ? 'Uploading…' : 'Upload'}
            </button>
          </form>

          <h2>Papers</h2>
          {papersError && <p role="alert">{papersError}</p>}
          {!papersError && papers === null && <p>Loading…</p>}
          {papers?.length === 0 && <p>No Papers yet — upload one above.</p>}
          {papers && papers.length > 0 && (
            <ul>
              {papers.map((paper) => (
                <li key={paper.id}>
                  {paper.filename} — {paper.status}
                  {paper.status === 'failed' && paper.error_message && (
                    <p role="alert">{paper.error_message}</p>
                  )}
                </li>
              ))}
            </ul>
          )}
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
