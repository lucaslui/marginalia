// Styled checkbox paired with its label — used by the copyright-confirmation gate on
// Paper upload (user story 2/3), where exact gating behavior must not change.
import type { InputHTMLAttributes, ReactNode } from 'react'
import { cn } from '../../lib/cn'

type CheckboxProps = InputHTMLAttributes<HTMLInputElement> & {
  label: ReactNode
}

export function Checkbox({ id, label, className, ...rest }: CheckboxProps) {
  return (
    <label htmlFor={id} className="flex cursor-pointer items-start gap-2 text-sm text-ink-2">
      <input
        id={id}
        type="checkbox"
        className={cn(
          'mt-0.5 size-4 shrink-0 rounded border-line-strong text-accent focus-visible:outline-none',
          'focus-visible:ring-2 focus-visible:ring-accent',
          className,
        )}
        {...rest}
      />
      <span>{label}</span>
    </label>
  )
}
