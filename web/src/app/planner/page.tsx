import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";

export default function PlannerPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Planner"
        description="Current planner state, stale regions, and the run trigger."
      />
      <EmptyState
        title="Not wired yet"
        description="This page will call GET /engagements/{id}/planner and POST /engagements/{id}/run once an engagement exists."
      />
    </PageContainer>
  );
}
