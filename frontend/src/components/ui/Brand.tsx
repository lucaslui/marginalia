// Wordmark for "Marginalia" — a typographic treatment, not an image/SVG logo file.
// The accent dot stands in for a marginal annotation mark.
import { cn } from '../../lib/cn'

type BrandProps = {
  className?: string
}

export function Brand({ className }: BrandProps) {
  return (
    <span className={cn('inline-flex items-baseline gap-0.5 text-lg font-semibold tracking-tight text-ink', className)}>
      Marginalia
      <span className="text-accent" aria-hidden>
        .
      </span>
    </span>
  )
}
