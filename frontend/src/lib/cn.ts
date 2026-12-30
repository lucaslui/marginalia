// Tiny classname joiner — intentionally not a dependency (clsx/tailwind-merge): the
// component set here is small and deliberately scoped, per ADR 0007.
export function cn(...classes: Array<string | false | null | undefined>): string {
  return classes.filter(Boolean).join(' ')
}
