"use client";

import { buttonVariants } from "@/components/ui/button";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";
import { useReport } from "@/features/report/useReport";
import { useEngagementId } from "@/hooks/useEngagementId";
import { describeApiError, getReportDownloadUrl } from "@/lib/api";

export function ReportView() {
  const { engagementId, setEngagementId } = useEngagementId();
  const query = useReport(engagementId);

  if (engagementId === null) {
    return (
      <EmptyState
        title="No engagement selected"
        description="Paste an existing engagement ID to view its report."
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
    <div className="flex flex-col gap-3">
      <a
        href={getReportDownloadUrl(engagementId, "pdf")}
        target="_blank"
        rel="noopener noreferrer"
        className={buttonVariants({ variant: "outline", size: "sm", className: "self-start" })}
      >
        Download PDF
      </a>
      {/* Shown as-is, unrendered — a faithful passthrough of exactly what the
          deterministic renderer produced (ADR-026), not re-interpreted by a
          markdown-to-HTML step (docs/roadmap.md's Phase B.7 follow-up notes
          this as a future typed-presentation improvement, deferred). */}
      <pre className="overflow-auto rounded-md border bg-muted/30 p-4 text-xs whitespace-pre-wrap">
        {query.data}
      </pre>
    </div>
  );
}
