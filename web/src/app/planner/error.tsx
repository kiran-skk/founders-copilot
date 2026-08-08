"use client";

import { RouteErrorBoundary } from "@/components/common/RouteErrorBoundary";

export default function PlannerError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return <RouteErrorBoundary route="planner" error={error} reset={reset} />;
}
