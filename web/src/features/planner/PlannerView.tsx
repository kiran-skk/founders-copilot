"use client";

import { ShieldAlert, ShieldCheck } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardAction, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { DetailRow } from "@/components/common/DetailRow";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";
import { usePlannerStatus } from "@/features/planner/usePlannerStatus";
import { useRunEngagement } from "@/features/planner/useRunEngagement";
import { useEngagementId } from "@/hooks/useEngagementId";
import { cn } from "@/lib/utils";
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
        description="Paste an existing engagement ID to view its planner status, or create one from the Dashboard."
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
      <FadeIn>
        <Card>
          <CardHeader>
            <CardTitle>Planner</CardTitle>
            {/* The page's one write action, previously buried below three
                read-only rows (PAGE_AUDIT.md) — now the obvious primary
                action, not an afterthought at the bottom of the card. */}
            <CardAction>
              <Button disabled={runMutation.isPending} onClick={() => runMutation.mutate()}>
                {runMutation.isPending ? "Running…" : "Run"}
              </Button>
            </CardAction>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <DetailRow label="Engagement status">
              <StatusBadge status={planner.status} />
            </DetailRow>
            <DetailRow label="Planner state">
              <StatusBadge status={planner.planner_state} />
            </DetailRow>
            <DetailRow label="Stale regions" align="start">
              {planner.stale_regions.length === 0 ? (
                <span className="text-muted-foreground">None</span>
              ) : (
                <div className="flex flex-wrap gap-1">
                  {planner.stale_regions.map((region) => (
                    <StatusBadge key={region} status="warning" label={region} />
                  ))}
                </div>
              )}
            </DetailRow>
            <p className="text-xs text-muted-foreground">
              Runs the full analytical chain synchronously — this can take a while for a real
              engagement (no background worker yet, docs/frontend_architecture.md §2).
            </p>
          </CardContent>
        </Card>
      </FadeIn>

      {runMutation.isError && (
        <RunMutationError error={runMutation.error} onRetry={() => runMutation.mutate()} />
      )}

      {runMutation.isSuccess && (
        // The one moment on this page that's actually "progress → result":
        // a synchronous run (no background worker yet) resolving into a
        // Run Result card that wasn't there a moment ago.
        <FadeIn>
          <Card>
            <CardHeader>
              <CardTitle className="text-sm">Run Result</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-4 text-sm">
              <DetailRow label="Status">
                <StatusBadge status={runMutation.data.status} />
              </DetailRow>
              <DetailRow label="Dispatched" align="start">
                <div className="flex flex-wrap gap-1">
                  {/* Each region's actual outcome, not an assumed "success" —
                      a halted run's last entry is the one that didn't succeed. */}
                  {runMutation.data.dispatched_regions.map(({ region, status }) => (
                    <StatusBadge key={region} status={status} label={region} />
                  ))}
                </div>
              </DetailRow>
              <DetailRow label="Stale regions">
                <span className="text-muted-foreground">
                  {runMutation.data.stale_regions.length === 0
                    ? "None"
                    : runMutation.data.stale_regions.join(", ")}
                </span>
              </DetailRow>

              {runMutation.data.red_team_verdict && (
                <div
                  className={cn(
                    "flex gap-2 rounded-md border p-3",
                    runMutation.data.proceed_to_report
                      ? "border-success/30 bg-success/5"
                      : "border-needs-input/30 bg-needs-input/5",
                  )}
                >
                  {runMutation.data.proceed_to_report ? (
                    <ShieldCheck className="h-4 w-4 shrink-0 text-success" />
                  ) : (
                    <ShieldAlert className="h-4 w-4 shrink-0 text-needs-input" />
                  )}
                  <div className="flex flex-col gap-0.5">
                    <p className="text-xs font-medium text-muted-foreground">
                      Red Team verdict —{" "}
                      {runMutation.data.proceed_to_report
                        ? "Ready for report"
                        : "Needs review before reporting"}
                    </p>
                    <p className="text-sm">{runMutation.data.red_team_verdict}</p>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </FadeIn>
      )}
    </div>
  );
}
