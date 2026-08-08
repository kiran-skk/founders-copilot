"use client";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { FadeIn } from "@/components/common/FadeIn";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EngagementIdForm } from "@/features/dashboard/EngagementIdForm";
import { RegionCard } from "@/features/graph/RegionCard";
import { useGraph } from "@/features/graph/useGraph";
import { useEngagementId } from "@/hooks/useEngagementId";
import { describeApiError } from "@/lib/api";

/**
 * B.7.1 — GET /engagements/{id}/graph as the page's one query: region
 * cards, no expansion. B.7.2 (region detail) lives one level down, inside
 * each `RegionCard`.
 */
export function GraphView() {
  const { engagementId, setEngagementId } = useEngagementId();
  const query = useGraph(engagementId);

  if (engagementId === null) {
    return (
      <EmptyState
        title="No engagement selected"
        description="Paste an existing engagement ID to view its Strategy Graph, or create one from the Dashboard."
        action={<EngagementIdForm onSubmit={setEngagementId} />}
      />
    );
  }

  if (query.isPending) {
    return <LoadingState lines={6} />;
  }

  if (query.isError) {
    const { title, message } = describeApiError(query.error);
    return <ErrorState title={title} message={message} onRetry={() => query.refetch()} />;
  }

  const graph = query.data;
  const staleSet = new Set(graph.stale_regions);

  return (
    <FadeIn>
      {/* @container: the region grid and dependency rows below size
          themselves off the page's own rendered width, not the viewport —
          this page is full-width today, but a viewport breakpoint would
          silently misbehave the moment it's ever embedded somewhere
          narrower (the same bug class already found and fixed once in
          StructuredDataView). */}
      <div className="@container/graph flex flex-col gap-4">
        <div className="flex items-center gap-2 text-sm">
          <span className="text-muted-foreground">Planner state</span>
          <StatusBadge status={graph.planner_state} />
          {graph.stale_regions.length > 0 && (
            <span className="text-muted-foreground">
              · {graph.stale_regions.length} stale region
              {graph.stale_regions.length === 1 ? "" : "s"}
            </span>
          )}
        </div>

        {/* @4xl, not @5xl: PageContainer's max-w-5xl (1024px) caps this
            container's own rendered width at ~976px after padding, so an
            @5xl (1024px) threshold could never actually fire at any
            viewport — verified against the Phase 5b visual baselines. */}
        <div className="grid grid-cols-1 gap-3 @2xl/graph:grid-cols-2 @4xl/graph:grid-cols-3">
          {graph.regions.map((region) => (
            <RegionCard
              key={region.region}
              engagementId={engagementId}
              region={region}
              isStale={staleSet.has(region.region)}
              reads={graph.capability_graph[region.region] ?? []}
            />
          ))}
        </div>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm">How regions connect</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {Object.entries(graph.capability_graph).map(([name, reads]) => (
              <div
                key={name}
                className="flex flex-col gap-1 @lg/graph:flex-row @lg/graph:items-center @lg/graph:gap-3"
              >
                <span className="w-36 shrink-0 text-sm font-medium capitalize">
                  {name.replaceAll("_", " ")}
                </span>
                {reads.length === 0 ? (
                  <span className="text-xs text-muted-foreground">No dependencies</span>
                ) : (
                  <div className="flex flex-wrap gap-1">
                    {reads.map((dependency) => (
                      <Badge key={dependency} variant="outline" className="capitalize">
                        {dependency.replaceAll("_", " ")}
                      </Badge>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </FadeIn>
  );
}
