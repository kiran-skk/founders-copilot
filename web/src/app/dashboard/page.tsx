import { Suspense } from "react";

import { LoadingState } from "@/components/common/LoadingState";
import { PageHeader } from "@/components/common/PageHeader";
import { DashboardView } from "@/features/dashboard/DashboardView";
import { PageContainer } from "@/components/layout/PageContainer";

export default function DashboardPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Dashboard"
        description="Create an engagement and track its progress."
      />
      {/* DashboardView reads the active engagement ID from the URL
          (useSearchParams via useEngagementId) — Next.js requires a Suspense
          boundary around that during static prerendering. */}
      <Suspense fallback={<LoadingState lines={4} />}>
        <DashboardView />
      </Suspense>
    </PageContainer>
  );
}
