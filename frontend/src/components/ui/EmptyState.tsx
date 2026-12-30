// Placeholder for an empty list ("No Knowledge Bases yet" / "No Papers yet").
import type { LucideIcon } from 'lucide-react'

type EmptyStateProps = {
  icon: LucideIcon
  message: string
}

export function EmptyState({ icon: Icon, message }: EmptyStateProps) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-lg border border-dashed border-line-strong px-6 py-10 text-center text-sm text-muted">
      <Icon className="size-6" aria-hidden />
      <p>{message}</p>
    </div>
  )
}
