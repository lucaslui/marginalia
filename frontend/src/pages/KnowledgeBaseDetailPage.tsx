// Knowledge Base detail view. Delete requires an explicit confirmation step (user
// story 6, both halves: Knowledge Base and Paper). Paper upload (user stories 2/3), the
// Papers list with extracted metadata (user story 4) and status (user story 5), and the
// Copyright Guardrail's re-confirmation prompt (user story 6/ADR 0003) live here too.
import { ArrowLeft, CheckCircle2, FileText, RefreshCw, Trash2 } from 'lucide-react'
import { type FormEvent, useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ConfirmDialog } from '../components/ConfirmDialog'
import { Badge, GuardrailBadge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { Checkbox } from '../components/ui/Checkbox'
import { EmptyState } from '../components/ui/EmptyState'
import { Input } from '../components/ui/Input'
import {
  deleteKnowledgeBase,
  deletePaper,
  errorMessage,
  getKnowledgeBase,
  listPapers,
  reconfirmCopyright,
  uploadPaper,
  type KnowledgeBase,
  type Paper,
} from '../lib/api'

function paperSubtitle(paper: Paper): string | null {
  const parts = [paper.authors.length > 0 ? paper.authors.join(', ') : null, paper.venue, paper.year?.toString()]
    .filter((part): part is string => Boolean(part))
  return parts.length > 0 ? parts.join(' — ') : null
}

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

  const [paperPendingDeletion, setPaperPendingDeletion] = useState<Paper | null>(null)
  const [deletingPaperId, setDeletingPaperId] = useState<string | null>(null)
  const [reconfirmingPaperId, setReconfirmingPaperId] = useState<string | null>(null)
  // Session-local only (resets on reload) — a lightweight "you just did this" indicator,
  // not a persisted audit field. The guardrail's badge/reason below it never disappears
  // regardless, so the fact a warning was once raised is never silently discarded.
  const [reconfirmedPaperIds, setReconfirmedPaperIds] = useState<Set<string>>(new Set())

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

  async function handleDeletePaper() {
    if (!id || !paperPendingDeletion) return
    const paperId = paperPendingDeletion.id
    setDeletingPaperId(paperId)
    try {
      await deletePaper(id, paperId)
      setPapers((current) => current?.filter((paper) => paper.id !== paperId) ?? current)
      setPaperPendingDeletion(null)
    } catch (err) {
      setPapersError(errorMessage(err))
    } finally {
      setDeletingPaperId(null)
    }
  }

  async function handleReconfirmCopyright(paper: Paper) {
    if (!id) return
    setReconfirmingPaperId(paper.id)
    try {
      const updated = await reconfirmCopyright(id, paper.id)
      setPapers((current) => current?.map((p) => (p.id === updated.id ? updated : p)) ?? current)
      setReconfirmedPaperIds((current) => new Set(current).add(paper.id))
    } catch (err) {
      setPapersError(errorMessage(err))
    } finally {
      setReconfirmingPaperId(null)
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
                {papers.map((paper) => {
                  const subtitle = paperSubtitle(paper)
                  return (
                    <li key={paper.id}>
                      <Card className="flex flex-col gap-2">
                        <div className="flex items-start justify-between gap-3">
                          <div className="flex min-w-0 flex-col gap-0.5">
                            <span className="flex items-center gap-2 font-medium text-ink">
                              <FileText className="size-4 shrink-0 text-muted" aria-hidden />
                              <span className="truncate">{paper.title ?? paper.filename}</span>
                            </span>
                            {paper.title && (
                              <span className="pl-6 text-xs text-muted">{paper.filename}</span>
                            )}
                            {subtitle && <span className="pl-6 text-xs text-ink-2">{subtitle}</span>}
                          </div>
                          <div className="flex shrink-0 items-center gap-2">
                            <Badge status={paper.status} />
                            <Button
                              variant="destructive"
                              className="px-2 py-1.5"
                              onClick={() => setPaperPendingDeletion(paper)}
                              aria-label={`Delete ${paper.title ?? paper.filename}`}
                            >
                              <Trash2 className="size-4" aria-hidden />
                            </Button>
                          </div>
                        </div>
                        {paper.status === 'failed' && paper.error_message && (
                          <p role="alert" className="text-sm text-danger">
                            {paper.error_message}
                          </p>
                        )}
                        {paper.copyright_guardrail_verdict === 'needs_reconfirmation' && (
                          <div className="flex flex-wrap items-center gap-2">
                            <GuardrailBadge reason={paper.copyright_guardrail_reason} />
                            {reconfirmedPaperIds.has(paper.id) ? (
                              <span className="inline-flex items-center gap-1 text-xs text-success">
                                <CheckCircle2 className="size-3.5" aria-hidden />
                                Re-confirmed
                              </span>
                            ) : (
                              <Button
                                variant="secondary"
                                className="px-2 py-1 text-xs"
                                loading={reconfirmingPaperId === paper.id}
                                onClick={() => handleReconfirmCopyright(paper)}
                              >
                                <RefreshCw className="size-3.5" aria-hidden />
                                Re-confirm
                              </Button>
                            )}
                          </div>
                        )}
                      </Card>
                    </li>
                  )
                })}
              </ul>
            )}
          </div>
        </>
      )}

      <ConfirmDialog
        id="delete-knowledge-base"
        open={confirmingDelete}
        title="Delete Knowledge Base"
        message={`Delete "${knowledgeBase?.name ?? ''}" and everything in it? This cannot be undone.`}
        confirmLabel={deleting ? 'Deleting…' : 'Delete'}
        busy={deleting}
        onCancel={() => setConfirmingDelete(false)}
        onConfirm={handleDelete}
      />

      <ConfirmDialog
        id={`delete-paper-${paperPendingDeletion?.id ?? 'none'}`}
        open={paperPendingDeletion !== null}
        title="Delete Paper"
        message={`Delete "${paperPendingDeletion?.title ?? paperPendingDeletion?.filename ?? ''}"? This cannot be undone.`}
        confirmLabel={deletingPaperId ? 'Deleting…' : 'Delete'}
        busy={deletingPaperId !== null}
        onCancel={() => setPaperPendingDeletion(null)}
        onConfirm={handleDeletePaper}
      />
    </section>
  )
}
