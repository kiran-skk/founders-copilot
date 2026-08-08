"use client";

import { Download } from "lucide-react";
import dynamic from "next/dynamic";

import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
import { useEngagement } from "@/features/dashboard/useEngagement";
import { useReport } from "@/features/dashboard/useReport";
import { getReportDownloadUrl } from "@/lib/api";

// See ReportView.tsx — same code-split, same reason: this chunk shouldn't
// load on Dashboard visits where the report isn't available yet.
const ReportContent = dynamic(
  () => import("@/components/common/ReportContent").then((mod) => mod.ReportContent),
  { loading: () => <LoadingState lines={5} />, ssr: false },
);

/**
 * Phase B.6 — GET /engagements/{id}/report as its own query. "Report not
 * yet available" (draft, nothing has run) isn't fetched at all, let alone
 * treated as an error — it's read directly off the engagement status
 * (docs/web_architecture.md §5). The Markdown is shown as-is, unrendered —
 * a faithful passthrough of exactly what the deterministic renderer
 * produced (ADR-026), not re-interpreted by a third-party markdown-to-HTML
 * step. PDF is a plain link to the existing endpoint, never fetched or
 * rendered client-side (docs/frontend_architecture.md §4).
 *
 * Phase 5c: owns its own `useEngagement(engagementId)` call rather than
 * taking `engagementStatus` as a prop from DashboardView — React Query
 * dedupes this against the identical query EngagementSummarySection already
 * runs (same queryKey, no extra network request), but it means this
 * section no longer has to wait for a parent to have already resolved
 * before it can even mount, fixing an avoidable load-time waterfall.
 *
 * When that shared engagement query itself errors, this section
 * deliberately does *not* render its own ErrorState — EngagementSummarySection
 * already owns that error prominently (same underlying failure, same
 * queryKey), and showing it twice on one page produced two competing
 * "Retry" buttons for a single problem, caught by the e2e suite.
 */
export function ReportSection({ engagementId }: { engagementId: string }) {
  const engagementQuery = useEngagement(engagementId);
  const reportAvailable = engagementQuery.data?.status !== undefined && engagementQuery.data.status !== "draft";
  const query = useReport(engagementId, reportAvailable);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Report</CardTitle>
      </CardHeader>
      <CardContent>
        {engagementQuery.isPending ? (
          <LoadingState lines={5} />
        ) : engagementQuery.isError ? (
          <p className="text-sm text-muted-foreground">
            Waiting on engagement status to load.
          </p>
        ) : !reportAvailable ? (
          <EmptyState
            title="Report not yet available"
            description="Run the Planner to generate the deterministic GTM report."
          />
        ) : query.isPending ? (
          <LoadingState lines={5} />
        ) : query.isError ? (
          <ErrorState message="Could not load the report." onRetry={() => query.refetch()} />
        ) : (
          <FadeIn>
            <div className="flex flex-col gap-3">
              <div className="max-h-96 overflow-auto rounded-md border p-3">
                <ReportContent markdown={query.data} />
              </div>
              <a
                href={getReportDownloadUrl(engagementId, "pdf")}
                target="_blank"
                rel="noopener noreferrer"
                className={buttonVariants({
                  variant: "outline",
                  size: "sm",
                  className: "gap-1.5 self-start",
                })}
              >
                <Download className="h-3.5 w-3.5" />
                Download PDF
              </a>
            </div>
          </FadeIn>
        )}
      </CardContent>
    </Card>
  );
}
