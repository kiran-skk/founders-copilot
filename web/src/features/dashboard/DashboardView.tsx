"use client";

import { DashboardLandingState } from "@/features/dashboard/DashboardLandingState";
import { EngagementSummarySection } from "@/features/dashboard/EngagementSummarySection";
import { PlannerStatusSection } from "@/features/dashboard/PlannerStatusSection";
import { RecentEventsSection } from "@/features/dashboard/RecentEventsSection";
import { ReportSection } from "@/features/dashboard/ReportSection";
import { useEngagementId } from "@/hooks/useEngagementId";

/**
 * Exercises all four query states from docs/web_architecture.md §5. Wires
 * GET /engagements/{id} (B.3), .../planner (B.4), .../events (B.5), and
 * .../report (B.6) — no graph or region detail yet, and no new
 * navigation; this is still the Dashboard.
 *
 * Phase 5c: each section below owns its query and mounts immediately off
 * `engagementId` (known synchronously from the URL) instead of this
 * component holding one `useEngagement` call and gating the whole page
 * behind it — that turned three independent queries into an artificial
 * two-step waterfall (engagement, then {planner, events, report}) for no
 * reason, since none of the sibling sections actually need the engagement
 * summary to have resolved first.
 */
export function DashboardView() {
  const { engagementId, setEngagementId, clearEngagementId } = useEngagementId();

  if (engagementId === null) {
    return <DashboardLandingState onReady={setEngagementId} />;
  }

  return (
    <div className="flex flex-col gap-4">
      <EngagementSummarySection engagementId={engagementId} onChangeEngagement={clearEngagementId} />
      <PlannerStatusSection engagementId={engagementId} />
      <RecentEventsSection engagementId={engagementId} />
      <ReportSection engagementId={engagementId} />
    </div>
  );
}
