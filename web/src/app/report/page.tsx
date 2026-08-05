import { EmptyState } from "@/components/common/EmptyState";
import { PageHeader } from "@/components/common/PageHeader";
import { PageContainer } from "@/components/layout/PageContainer";

export default function ReportPage() {
  return (
    <PageContainer>
      <PageHeader
        title="Report"
        description="The deterministic Markdown report, with a PDF download."
      />
      <EmptyState
        title="Not wired yet"
        description="This page will call GET /engagements/{id}/report once an engagement exists."
      />
    </PageContainer>
  );
}
