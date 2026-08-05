import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";

export default function DashboardPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Dashboard"
        description="Create an engagement and track its progress."
      />
      <EmptyState
        title="No engagement yet"
        description="Wiring this page to POST /engagements and GET /engagements/{id} is Phase B.3."
      />
    </PageContainer>
  );
}
