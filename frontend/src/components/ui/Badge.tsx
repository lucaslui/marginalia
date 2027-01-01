// Status badge for a Paper (`processing`/`ready`/`failed`), using the semantic status
// tokens — never a raw Tailwind color.
import { AlertTriangle, CheckCircle2, Loader2 } from 'lucide-react'
import type { PaperStatus } from '../../lib/api'
import { cn } from '../../lib/cn'

type BadgeTone = 'success' | 'warning' | 'danger' | 'info'

const toneClasses: Record<BadgeTone, string> = {
  success: 'bg-success-soft text-success',
  warning: 'bg-warning-soft text-warning',
  danger: 'bg-danger-soft text-danger',
  info: 'bg-info-soft text-info',
}

const statusConfig: Record<PaperStatus, { label: string; tone: BadgeTone; Icon: typeof Loader2 }> = {
  processing: { label: 'Processing', tone: 'info', Icon: Loader2 },
  ready: { label: 'Ready', tone: 'success', Icon: CheckCircle2 },
  failed: { label: 'Failed', tone: 'danger', Icon: AlertTriangle },
}

type BadgeProps = {
  status: PaperStatus
  className?: string
}

export function Badge({ status, className }: BadgeProps) {
  const { label, tone, Icon } = statusConfig[status]
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium',
        toneClasses[tone],
        className,
      )}
    >
      <Icon className={cn('size-3.5', status === 'processing' && 'animate-spin')} aria-hidden />
      {label}
    </span>
  )
}

// The Copyright Guardrail's warning (`docs/GLOSSARY.md`, ADR 0003) — a sibling of the
// status pill above, sharing the same semantic warning tone rather than a one-off color.
type GuardrailBadgeProps = {
  reason: string | null
  className?: string
}

export function GuardrailBadge({ reason, className }: GuardrailBadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium',
        toneClasses.warning,
        className,
      )}
      title={reason ?? undefined}
    >
      <AlertTriangle className="size-3.5" aria-hidden />
      Needs copyright re-confirmation
    </span>
  )
}
