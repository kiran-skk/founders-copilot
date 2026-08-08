"use client";

import { RouteErrorBoundary } from "@/components/common/RouteErrorBoundary";

export default function DashboardError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return <RouteErrorBoundary route="dashboard" error={error} reset={reset} />;
}
