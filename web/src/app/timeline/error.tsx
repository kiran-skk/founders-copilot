"use client";

import { RouteErrorBoundary } from "@/components/common/RouteErrorBoundary";

export default function TimelineError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return <RouteErrorBoundary route="timeline" error={error} reset={reset} />;
}
