// Panel wrapper for list items / detail sections.
import type { HTMLAttributes } from 'react'
import { cn } from '../../lib/cn'

type CardProps = HTMLAttributes<HTMLDivElement>

export function Card({ className, ...rest }: CardProps) {
  return (
    <div
      className={cn('rounded-lg border border-line bg-surface p-4 shadow-sm', className)}
      {...rest}
    />
  )
}
