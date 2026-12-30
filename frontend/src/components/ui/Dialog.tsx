// Modal primitive built on the native <dialog> element (not a custom focus-trap
// implementation) — showModal()/close() give us focus management, Escape-to-cancel and
// a ::backdrop for free, while staying styleable and easy to drive in tests.
import { useEffect, useRef, type ReactNode } from 'react'
import { cn } from '../../lib/cn'

type DialogProps = {
  open: boolean
  onCancel: () => void
  labelledBy: string
  children: ReactNode
  className?: string
}

export function Dialog({ open, onCancel, labelledBy, children, className }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = ref.current
    if (!dialog) return
    if (open && !dialog.open) dialog.showModal()
    if (!open && dialog.open) dialog.close()
  }, [open])

  return (
    <dialog
      ref={ref}
      onCancel={onCancel}
      aria-labelledby={labelledBy}
      className={cn(
        'm-auto w-full max-w-md rounded-lg border border-line bg-surface p-6 text-ink shadow-lg backdrop:bg-ink/40',
        className,
      )}
    >
      {children}
    </dialog>
  )
}
