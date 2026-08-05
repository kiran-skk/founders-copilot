import { Suspense, type ReactNode } from "react";

import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";

/**
 * The application frame: Sidebar + TopBar + a scrollable content area.
 * Contains no API calls and no business logic — every page decides its own
 * content via `PageContainer` and the four query states in `components/common/`.
 */
export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="flex h-full">
      {/* Sidebar reads ?id= via useSearchParams to carry the active
          engagement across pages — Next.js requires a Suspense boundary
          around that during static prerendering. */}
      <Suspense fallback={<div className="h-full w-56 shrink-0 border-r bg-sidebar" />}>
        <Sidebar />
      </Suspense>
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />
        <main className="min-h-0 flex-1 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}
