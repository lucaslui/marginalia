// Knowledge Base detail view. Delete requires an explicit confirmation step (user
// story 6). Paper upload (user stories 2/3) and the Papers list (user story 5,
// minimally — status and error only, not live progress) live here too.
import { ArrowLeft, FileText, Trash2 } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { Checkbox } from '../components/ui/Checkbox'
import { EmptyState } from '../components/ui/EmptyState'
import { Input } from '../components/ui/Input'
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
    <section className="flex flex-col gap-6">
      <Link to="/" className="inline-flex w-fit items-center gap-1.5 text-sm text-ink-2 no-underline hover:text-ink">
        <ArrowLeft className="size-4" aria-hidden />
        Back to Knowledge Bases
      </Link>

      {error && (
        <p role="alert" className="text-sm text-danger">
          {error}
        </p>
      )}
      {!error && !knowledgeBase && <p className="text-sm text-muted">Loading…</p>}

      {knowledgeBase && (
        <>
          <div className="flex items-start justify-between gap-4">
            <div>
              <h1 className="font-display text-3xl tracking-wide text-ink">{knowledgeBase.name}</h1>
              <p className="mt-1 text-sm text-muted">
                Created {new Date(knowledgeBase.created_at).toLocaleString()}
              </p>
            </div>
            <Button variant="destructive" onClick={() => setConfirmingDelete(true)}>
              <Trash2 className="size-4" aria-hidden />
              Delete Knowledge Base
            </Button>
          </div>

          <Card className="flex flex-col gap-4">
            <h2 className="text-lg font-semibold text-ink">Upload a Paper</h2>
            <form onSubmit={handleUpload} className="flex flex-col gap-4">
              <div>
                <label htmlFor="paper-file" className="mb-1.5 block text-sm font-medium text-ink-2">
                  PDF file
                </label>
                <Input
                  id="paper-file"
                  type="file"
                  accept="application/pdf,.pdf"
                  onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                  required
                />
              </div>
              <Checkbox
                id="copyright-confirmed"
                checked={copyrightConfirmed}
                onChange={(event) => setCopyrightConfirmed(event.target.checked)}
                label="I have the right to process this document (open license, fair use, or my own authorization)"
              />
              {uploadError && (
                <p role="alert" className="text-sm text-danger">
                  {uploadError}
                </p>
              )}
              <Button type="submit" disabled={!file || !copyrightConfirmed} loading={uploading} className="w-fit">
                {uploading ? 'Uploading…' : 'Upload'}
              </Button>
            </form>
          </Card>

          <div className="flex flex-col gap-3">
            <h2 className="text-lg font-semibold text-ink">Papers</h2>
            {papersError && (
              <p role="alert" className="text-sm text-danger">
                {papersError}
              </p>
            )}
            {!papersError && papers === null && <p className="text-sm text-muted">Loading…</p>}
            {papers?.length === 0 && (
              <EmptyState icon={FileText} message="No Papers yet — upload one above." />
            )}
            {papers && papers.length > 0 && (
              <ul className="flex flex-col gap-2">
                {papers.map((paper) => (
                  <li key={paper.id}>
                    <Card className="flex flex-col gap-2">
                      <div className="flex items-center justify-between gap-3">
                        <span className="flex items-center gap-2 font-medium text-ink">
                          <FileText className="size-4 shrink-0 text-muted" aria-hidden />
                          {paper.filename}
                        </span>
                        <Badge status={paper.status} />
                      </div>
                      {paper.status === 'failed' && paper.error_message && (
                        <p role="alert" className="text-sm text-danger">
                          {paper.error_message}
                        </p>
                      )}
                    </Card>
                  </li>
                ))}
              </ul>
            )}
          </div>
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
