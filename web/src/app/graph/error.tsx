"use client";

import { RouteErrorBoundary } from "@/components/common/RouteErrorBoundary";

export default function GraphError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return <RouteErrorBoundary route="graph" error={error} reset={reset} />;
}
