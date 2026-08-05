import { Suspense } from "react";

import { LoadingState } from "@/components/common/LoadingState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";
import { GraphView } from "@/features/graph/GraphView";

export default function GraphPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Strategy Graph"
        description="Every region's current record, version, and status."
      />
      {/* GraphView reads the active engagement ID from the URL
          (useSearchParams via useEngagementId) — Next.js requires a
          Suspense boundary around that during static prerendering. */}
      <Suspense fallback={<LoadingState lines={6} />}>
        <GraphView />
      </Suspense>
    </PageContainer>
  );
}
