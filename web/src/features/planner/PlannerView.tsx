"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";
import { usePlannerStatus } from "@/features/planner/usePlannerStatus";
import { useRunEngagement } from "@/features/planner/useRunEngagement";
import { useEngagementId } from "@/hooks/useEngagementId";
import { describeApiError } from "@/lib/api";

function RunMutationError({ error, onRetry }: { error: unknown; onRetry: () => void }) {
  const { title, message } = describeApiError(error);
  return <ErrorState title={title} message={message} onRetry={onRetry} />;
}

export function PlannerView() {
  const { engagementId, setEngagementId } = useEngagementId();
  const query = usePlannerStatus(engagementId);
  const runMutation = useRunEngagement(engagementId ?? "");

  if (engagementId === null) {
    return (
      <EmptyState
        title="No engagement selected"
        description="Paste an existing engagement ID to view its planner status."
        action={<EngagementIdForm onSubmit={setEngagementId} />}
      />
    );
  }

  if (query.isPending) {
    return <LoadingState lines={4} />;
  }

  if (query.isError) {
    const { title, message } = describeApiError(query.error);
    return <ErrorState title={title} message={message} onRetry={() => query.refetch()} />;
  }

  const planner = query.data;

  return (
    <div className="flex flex-col gap-4">
      <Card>
        <CardHeader>
          <CardTitle>Planner</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <div className="flex items-center gap-2 text-sm">
            <span className="w-32 shrink-0 text-muted-foreground">Engagement status</span>
            <StatusBadge status={planner.status} />
          </div>
          <div className="flex items-center gap-2 text-sm">
            <span className="w-32 shrink-0 text-muted-foreground">Planner state</span>
            <StatusBadge status={planner.planner_state} />
          </div>
          <div className="flex items-start gap-2 text-sm">
            <span className="w-32 shrink-0 text-muted-foreground">Stale regions</span>
            {planner.stale_regions.length === 0 ? (
              <span className="text-muted-foreground">None</span>
            ) : (
              <div className="flex flex-wrap gap-1">
                {planner.stale_regions.map((region) => (
                  <StatusBadge key={region} status="warning" label={region} />
                ))}
              </div>
            )}
          </div>

          <Button
            className="mt-2 self-start"
            disabled={runMutation.isPending}
            onClick={() => runMutation.mutate()}
          >
            {runMutation.isPending ? "Running…" : "Run"}
          </Button>
          <p className="text-xs text-muted-foreground">
            Runs the full analytical chain synchronously — this can take a while for a real
            engagement (no background worker yet, docs/frontend_architecture.md §2).
          </p>
        </CardContent>
      </Card>

      {runMutation.isError && (
        <RunMutationError error={runMutation.error} onRetry={() => runMutation.mutate()} />
      )}

      {runMutation.isSuccess && (
        <Card>
          <CardHeader>
            <CardTitle className="text-sm">Run Result</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 text-sm">
            <div className="flex items-center gap-2">
              <span className="w-32 shrink-0 text-muted-foreground">Status</span>
              <StatusBadge status={runMutation.data.status} />
            </div>
            <div className="flex items-start gap-2">
              <span className="w-32 shrink-0 text-muted-foreground">Dispatched</span>
              <div className="flex flex-wrap gap-1">
                {/* Each region's actual outcome, not an assumed "success" —
                    a halted run's last entry is the one that didn't succeed. */}
                {runMutation.data.dispatched_regions.map(({ region, status }) => (
                  <StatusBadge key={region} status={status} label={region} />
                ))}
              </div>
            </div>
            {runMutation.data.red_team_verdict && (
              <div className="flex items-start gap-2">
                <span className="w-32 shrink-0 text-muted-foreground">Red Team verdict</span>
                <span>{runMutation.data.red_team_verdict}</span>
              </div>
            )}
            <div className="flex items-start gap-2">
              <span className="w-32 shrink-0 text-muted-foreground">Stale regions</span>
              <span className="text-muted-foreground">
                {runMutation.data.stale_regions.length === 0
                  ? "None"
                  : runMutation.data.stale_regions.join(", ")}
              </span>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
