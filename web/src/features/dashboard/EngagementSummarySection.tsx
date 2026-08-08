"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { DetailRow } from "@/components/common/DetailRow";
import { ErrorState } from "@/components/common/ErrorState";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useEngagement } from "@/features/dashboard/useEngagement";
import { describeApiError } from "@/lib/api";

/**
 * Extracted out of DashboardView (Phase 5c) so it owns its own
 * `useEngagement` query like every sibling section already does
 * (PlannerStatusSection, RecentEventsSection, ReportSection) — previously
 * DashboardView held this query itself and gated the *entire* page behind
 * it, so the sibling sections (which only need `engagementId`, already
 * known synchronously from the URL) waited on a fetch they didn't actually
 * depend on. Now all four sections' queries fire concurrently on mount.
 */
export function EngagementSummarySection({
  engagementId,
  onChangeEngagement,
}: {
  engagementId: string;
  onChangeEngagement: () => void;
}) {
  const query = useEngagement(engagementId);

  if (query.isPending) {
    return <LoadingState lines={4} />;
  }

  if (query.isError) {
    const { title, message } = describeApiError(query.error);
    return <ErrorState title={title} message={message} onRetry={() => query.refetch()} />;
  }

  const engagement = query.data;
  return (
    <FadeIn>
      <Card>
        <CardHeader>
          <CardTitle>{engagement.company_name}</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <DetailRow label="Status">
            <StatusBadge status={engagement.status} />
          </DetailRow>
          <DetailRow label="Planner state">
            <StatusBadge status={engagement.planner_state} />
          </DetailRow>
          <DetailRow label="Created">
            <span>{new Date(engagement.created_at).toLocaleString()}</span>
          </DetailRow>
          <Button variant="outline" size="sm" className="mt-2 self-start" onClick={onChangeEngagement}>
            Change engagement
          </Button>
        </CardContent>
      </Card>
    </FadeIn>
  );
}
