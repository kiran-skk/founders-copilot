"use client";

import { useEffect } from "react";

import { ErrorState } from "@/components/common/ErrorState";
import { PageContainer } from "@/components/layout/PageContainer";
import { reportError } from "@/lib/errorReporting";

/**
 * The shared body for every route's `error.tsx` (Phase 5e) — Next.js
 * remounts `layout.tsx`'s children with this in place of the page when a
 * render throws, but `AppShell` (sidebar/topbar) stays mounted, so one
 * page's crash doesn't blank the whole app, only that page's content area.
 */
export function RouteErrorBoundary({
  route,
  error,
  reset,
}: {
  route: string;
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    reportError(error, { route, digest: error.digest });
  }, [error, route]);

  return (
    <PageContainer>
      <ErrorState
        title="Something went wrong"
        message="This page hit an unexpected error. Your other pages and data are unaffected — try again, or navigate elsewhere."
        onRetry={reset}
      />
    </PageContainer>
  );
}
