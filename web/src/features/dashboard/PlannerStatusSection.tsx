"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { DetailRow } from "@/components/common/DetailRow";
import { ErrorState } from "@/components/common/ErrorState";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { usePlannerStatus } from "@/features/dashboard/usePlannerStatus";

/**
 * Phase B.4 — `GET /engagements/{id}/planner` as its own query, its own
 * loading/error/success states, independent of the engagement summary
 * above it (docs/web_architecture.md §5). Not merged into the same card:
 * the two endpoints have separate lifecycles even though this one is only
 * enabled once the engagement ID is already confirmed valid.
 */
export function PlannerStatusSection({ engagementId }: { engagementId: string }) {
  const query = usePlannerStatus(engagementId);

  if (query.isPending) {
    return <LoadingState lines={2} />;
  }

  if (query.isError) {
    return (
      <ErrorState message="Could not load planner status." onRetry={() => query.refetch()} />
    );
  }

  const planner = query.data;
  return (
    <FadeIn>
      <Card>
        <CardHeader>
          <CardTitle>Planner</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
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
        </CardContent>
      </Card>
    </FadeIn>
  );
}
