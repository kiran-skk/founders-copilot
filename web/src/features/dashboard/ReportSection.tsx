"use client";

import { Download } from "lucide-react";

import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { ReportContent } from "@/components/common/ReportContent";
import { useReport } from "@/features/dashboard/useReport";
import { getReportDownloadUrl } from "@/lib/api";
import type { EngagementStatus } from "@/types/dto";

/**
 * Phase B.6 — GET /engagements/{id}/report as its own query. "Report not
 * yet available" (draft, nothing has run) isn't fetched at all, let alone
 * treated as an error — it's read directly off the engagement status
 * DashboardView already has, no extra request needed to know that
 * (docs/web_architecture.md §5). The Markdown is shown as-is, unrendered —
 * a faithful passthrough of exactly what the deterministic renderer
 * produced (ADR-026), not re-interpreted by a third-party markdown-to-HTML
 * step. PDF is a plain link to the existing endpoint, never fetched or
 * rendered client-side (docs/frontend_architecture.md §4).
 */
export function ReportSection({
  engagementId,
  engagementStatus,
}: {
  engagementId: string;
  engagementStatus: EngagementStatus;
}) {
  const reportAvailable = engagementStatus !== "draft";
  const query = useReport(engagementId, reportAvailable);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Report</CardTitle>
      </CardHeader>
      <CardContent>
        {!reportAvailable ? (
          <EmptyState
            title="Report not yet available"
            description="Run the Planner to generate the deterministic GTM report."
          />
        ) : query.isPending ? (
          <LoadingState lines={5} />
        ) : query.isError ? (
          <ErrorState message="Could not load the report." onRetry={() => query.refetch()} />
        ) : (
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
        )}
      </CardContent>
    </Card>
  );
}
