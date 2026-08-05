import { Suspense } from "react";

import { LoadingState } from "@/components/common/LoadingState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";
import { PlannerView } from "@/features/planner/PlannerView";

export default function PlannerPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Planner"
        description="Current planner state, stale regions, and the run trigger."
      />
      {/* PlannerView reads the active engagement ID from the URL
          (useSearchParams via useEngagementId) — Next.js requires a
          Suspense boundary around that during static prerendering. */}
      <Suspense fallback={<LoadingState lines={4} />}>
        <PlannerView />
      </Suspense>
    </PageContainer>
  );
}
