import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";

export default function GraphPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Strategy Graph"
        description="Every region's current record, version, and status."
      />
      <EmptyState
        title="Not wired yet"
        description="This page will call GET /engagements/{id}/graph once an engagement exists."
      />
    </PageContainer>
  );
}
