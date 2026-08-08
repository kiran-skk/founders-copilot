"use client";

import { RouteErrorBoundary } from "@/components/common/RouteErrorBoundary";

export default function ReportError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return <RouteErrorBoundary route="report" error={error} reset={reset} />;
}
