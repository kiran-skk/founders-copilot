/**
 * Phase 5e — the app's one error-reporting surface. Console-only for now
 * (structured, with context) since no external error-tracking vendor
 * (Sentry, etc.) has been chosen — adding one is a real product/cost
 * decision, not something to slip in unilaterally while hardening error
 * handling. If that decision gets made, this is the one place to wire it.
 */
export function reportError(error: unknown, context?: Record<string, unknown>): void {
  console.error("[error-reporting]", error, context ?? {});
}

/**
 * Catches errors React's own boundaries can't: exceptions thrown outside
 * a render (event handlers, timers, non-awaited promises) and unhandled
 * promise rejections. Installed once at the app root (`AppProviders`).
 */
export function installGlobalErrorHandlers(): () => void {
  const onError = (event: ErrorEvent) => {
    reportError(event.error ?? event.message, { source: "window.onerror" });
  };
  const onUnhandledRejection = (event: PromiseRejectionEvent) => {
    reportError(event.reason, { source: "unhandledrejection" });
  };

  window.addEventListener("error", onError);
  window.addEventListener("unhandledrejection", onUnhandledRejection);

  return () => {
    window.removeEventListener("error", onError);
    window.removeEventListener("unhandledrejection", onUnhandledRejection);
  };
}
