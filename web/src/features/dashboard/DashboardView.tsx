"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";
import { useEngagement } from "@/features/dashboard/useEngagement";
import { useEngagementId } from "@/hooks/useEngagementId";
import { ApiError } from "@/lib/api";

/**
 * Exercises all four query states from docs/web_architecture.md §5. Only
 * wires GET /engagements/{id} — no graph, report, events, or planner
 * polling here (Phase B.3's deliberate boundary).
 */
export function DashboardView() {
  const { engagementId, setEngagementId, clearEngagementId } = useEngagementId();
  const query = useEngagement(engagementId);

  if (engagementId === null) {
    return (
      <EmptyState
        title="No engagement selected"
        description="Paste an existing engagement ID to view its status."
        action={<EngagementIdForm onSubmit={setEngagementId} />}
      />
    );
  }

  if (query.isPending) {
    return <LoadingState lines={4} />;
  }

  if (query.isError) {
    const isNotFound = query.error instanceof ApiError && query.error.status === 404;
    const message = isNotFound
      ? "No engagement exists with that ID."
      : query.error instanceof ApiError
        ? query.error.message
        : "Could not reach the Application API.";
    return (
      <ErrorState
        title={isNotFound ? "Engagement not found" : "Something went wrong"}
        message={message}
        onRetry={() => query.refetch()}
      />
    );
  }

  const engagement = query.data;
  return (
    <Card>
      <CardHeader>
        <CardTitle>{engagement.company_name}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <div className="flex items-center gap-2 text-sm">
          <span className="w-32 shrink-0 text-muted-foreground">Status</span>
          <StatusBadge status={engagement.status} />
        </div>
        <div className="flex items-center gap-2 text-sm">
          <span className="w-32 shrink-0 text-muted-foreground">Planner state</span>
          <StatusBadge status={engagement.planner_state} />
        </div>
        <div className="flex items-center gap-2 text-sm">
          <span className="w-32 shrink-0 text-muted-foreground">Created</span>
          <span>{new Date(engagement.created_at).toLocaleString()}</span>
        </div>
        <Button
          variant="outline"
          size="sm"
          className="mt-2 self-start"
          onClick={clearEngagementId}
        >
          Change engagement
        </Button>
      </CardContent>
    </Card>
  );
}
