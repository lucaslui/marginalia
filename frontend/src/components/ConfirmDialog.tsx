// An explicit confirmation step before a destructive action (user story 6: delete a
// Knowledge Base only after an explicit confirmation, never on a single accidental
// click). Built on the `Dialog` primitive — same explicit-confirm-step behavior and
// API as before this component was restyled.
import { Button } from './ui/Button'
import { Dialog } from './ui/Dialog'

type ConfirmDialogProps = {
  // A page can render more than one ConfirmDialog at once (e.g. a Knowledge Base's and
  // a Paper's delete confirmation both mounted, only one ever `open` at a time) — `id`
  // must be unique per instance so each dialog's `aria-labelledby` points at its own
  // heading, not whichever instance happened to render its `id` first.
  id: string
  open: boolean
  title: string
  message: string
  confirmLabel: string
  busy?: boolean
  onConfirm: () => void
  onCancel: () => void
}

export function ConfirmDialog({
  id,
  open,
  title,
  message,
  confirmLabel,
  busy,
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  const titleId = `${id}-title`
  return (
    <Dialog open={open} onCancel={onCancel} labelledBy={titleId}>
      <h2 id={titleId} className="text-base font-semibold text-ink">
        {title}
      </h2>
      <p className="mt-2 text-sm text-ink-2">{message}</p>
      <menu className="m-0 mt-6 flex list-none justify-end gap-2 p-0">
        <Button type="button" variant="secondary" onClick={onCancel} disabled={busy}>
          Cancel
        </Button>
        <Button
          type="button"
          variant="destructive"
          onClick={onConfirm}
          disabled={busy}
          loading={busy}
          autoFocus
        >
          {confirmLabel}
        </Button>
      </menu>
    </Dialog>
  )
}
