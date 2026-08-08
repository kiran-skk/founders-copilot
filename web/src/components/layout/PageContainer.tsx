import type { ReactNode } from "react";

/** Consistent page padding/max-width — used inside a page, not by `AppShell`
 * itself, so a page can opt out if it ever genuinely needs full width. */
export function PageContainer({ children }: { children: ReactNode }) {
  return <div className="mx-auto w-full max-w-5xl p-4 sm:p-6">{children}</div>;
}
