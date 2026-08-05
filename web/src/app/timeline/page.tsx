import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";

export default function TimelinePage() {
  return (
    <PageContainer>
      <PageHeader
        title="Timeline"
        description="The append-only event log for an engagement."
      />
      <EmptyState
        title="Not wired yet"
        description="This page will call GET /engagements/{id}/events once an engagement exists."
      />
    </PageContainer>
  );
}
