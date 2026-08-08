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
      {/* Hidden until focused: the first Tab stop for a keyboard user,
          letting them jump past the nav straight to page content. */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-50 focus:rounded-md focus:bg-background focus:px-3 focus:py-2 focus:text-sm focus:font-medium focus:shadow-lg focus:outline-none focus:ring-2 focus:ring-ring"
      >
        Skip to content
      </a>
      {/* Sidebar reads ?id= via useSearchParams to carry the active
          engagement across pages — Next.js requires a Suspense boundary
          around that during static prerendering. Hidden below lg: below
          that width there's no room for a permanent 224px rail, so
          TopBar's hamburger opens the same Sidebar in a Sheet instead. */}
      <Suspense fallback={<div className="hidden h-full w-56 shrink-0 border-r bg-sidebar lg:block" />}>
        <div className="hidden h-full lg:block">
          <Sidebar />
        </div>
      </Suspense>
      <div className="flex min-w-0 flex-1 flex-col">
        <TopBar />
        <main id="main-content" className="min-h-0 flex-1 overflow-y-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
