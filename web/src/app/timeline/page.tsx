import { Suspense } from "react";

import { LoadingState } from "@/components/common/LoadingState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";
import { TimelineView } from "@/features/timeline/TimelineView";

export default function TimelinePage() {
  return (
    <PageContainer>
      <PageHeader title="Timeline" description="The append-only event log for an engagement." />
      {/* TimelineView reads the active engagement ID from the URL
          (useSearchParams via useEngagementId) — Next.js requires a
          Suspense boundary around that during static prerendering. */}
      <Suspense fallback={<LoadingState lines={6} />}>
        <TimelineView />
      </Suspense>
    </PageContainer>
  );
}
