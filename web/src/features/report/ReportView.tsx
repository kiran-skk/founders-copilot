"use client";

import { Download } from "lucide-react";
import dynamic from "next/dynamic";

import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";
import { useReport } from "@/features/report/useReport";
import { useEngagementId } from "@/hooks/useEngagementId";
import { describeApiError, getReportDownloadUrl } from "@/lib/api";

// react-markdown + remark-breaks only load when this component actually
// renders (Report page, or Dashboard's ReportSection) — Phase 5c found
// this ~116KB chunk was being fetched even on routes that never show
// Markdown (e.g. Dashboard with no report yet available).
const ReportContent = dynamic(
  () => import("@/components/common/ReportContent").then((mod) => mod.ReportContent),
  { loading: () => <LoadingState lines={5} />, ssr: false },
);

export function ReportView() {
  const { engagementId, setEngagementId } = useEngagementId();
  const query = useReport(engagementId);

  if (engagementId === null) {
    return (
      <EmptyState
        title="No engagement selected"
        description="Paste an existing engagement ID to view its report, or create one from the Dashboard."
        action={<EngagementIdForm onSubmit={setEngagementId} />}
      />
    );
  }

  if (query.isPending) {
    return <LoadingState lines={8} />;
  }

  if (query.isError) {
    const { title, message } = describeApiError(query.error);
    return <ErrorState title={title} message={message} onRetry={() => query.refetch()} />;
  }

  return (
    <FadeIn>
      <div className="flex flex-col gap-4">
        <a
          href={getReportDownloadUrl(engagementId, "pdf")}
          target="_blank"
          rel="noopener noreferrer"
          className={buttonVariants({ variant: "outline", size: "sm", className: "self-start gap-1.5" })}
        >
          <Download className="h-3.5 w-3.5" />
          Download PDF
        </a>
        <Card>
          <CardContent>
            {/* Real Markdown rendering (ReportContent) — the content itself is
                still an unmodified passthrough of what the deterministic
                backend renderer produced (ADR-026), only its presentation
                changed. */}
            <ReportContent markdown={query.data} />
          </CardContent>
        </Card>
      </div>
    </FadeIn>
  );
}
