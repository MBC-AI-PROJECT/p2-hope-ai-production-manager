export function resolvePreflightScope(mode: string | undefined) {
  if (mode === undefined || mode === 'reader') return {
    mode: 'reader' as const, scope: 'PRJ-001-B04-READONLY-PREFLIGHT', inputMode: null,
  }
  if (mode === 'final_readonly') return {
    mode: 'final_readonly' as const,
    scope: 'PRJ-001-FINAL-READONLY-DIAGNOSTIC-NO-BUSINESS-EXECUTION',
    inputMode: 'FRESH-GET-BASELINE-CHECK-THEN-LOCAL-SNAPSHOT-REPLAY',
  }
  throw new Error('Unknown P2_PREFLIGHT_SCOPE_MODE; use reader or final_readonly.')
}

declare const __P2_PREFLIGHT_SCOPE_MODE__: string
export const preflightConfiguration = resolvePreflightScope(
  typeof __P2_PREFLIGHT_SCOPE_MODE__ === 'undefined' ? undefined : __P2_PREFLIGHT_SCOPE_MODE__,
)
