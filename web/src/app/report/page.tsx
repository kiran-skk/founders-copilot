import { Suspense } from "react";

import { LoadingState } from "@/components/common/LoadingState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";
import { ReportView } from "@/features/report/ReportView";

export default function ReportPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Report"
        description="The deterministic Markdown report, with a PDF download."
      />
      {/* ReportView reads the active engagement ID from the URL
          (useSearchParams via useEngagementId) — Next.js requires a
          Suspense boundary around that during static prerendering. */}
      <Suspense fallback={<LoadingState lines={8} />}>
        <ReportView />
      </Suspense>
    </PageContainer>
  );
}
