"use client";

import { ChevronDown, ChevronRight } from "lucide-react";
import { useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useRegionDetail } from "@/features/graph/useRegionDetail";
import type { RegionDebugInfo } from "@/types/dto";

function JsonBlock({ data }: { data: Record<string, unknown> | null }) {
  if (data === null || Object.keys(data).length === 0) {
    return <p className="text-xs text-muted-foreground">None</p>;
  }
  return (
    <pre className="overflow-auto rounded-md border bg-muted/30 p-2 text-xs whitespace-pre-wrap">
      {JSON.stringify(data, null, 2)}
    </pre>
  );
}

export function RegionCard({
  engagementId,
  region,
  isStale,
}: {
  engagementId: string;
  region: RegionDebugInfo;
  isStale: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  // One request per expansion (B.7.2) — disabled until the card is opened.
  const detail = useRegionDetail(engagementId, region.region, expanded);

  return (
    <Card>
      <CardHeader
        data-testid={`region-card-${region.region}`}
        className="cursor-pointer select-none"
        onClick={() => setExpanded((value) => !value)}
      >
        <CardTitle className="flex items-center justify-between text-sm">
          <span className="flex items-center gap-1.5">
            {expanded ? (
              <ChevronDown className="h-3.5 w-3.5" />
            ) : (
              <ChevronRight className="h-3.5 w-3.5" />
            )}
            {region.region.replaceAll("_", " ")}
          </span>
          {isStale && <StatusBadge status="warning" label="stale" />}
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        {region.current === null ? (
          <p className="text-muted-foreground">Not available</p>
        ) : (
          <>
            <div className="flex items-center gap-2">
              <span className="w-24 shrink-0 text-muted-foreground">Version</span>
              <span>{region.current.version}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-24 shrink-0 text-muted-foreground">Status</span>
              <StatusBadge status={region.current.record_status} />
            </div>
            <div className="flex items-center gap-2">
              <span className="w-24 shrink-0 text-muted-foreground">Confidence</span>
              <span>{region.current.confidence}</span>
            </div>
          </>
        )}

        {expanded && region.current !== null && (
          <div className="mt-2 flex flex-col gap-3 border-t pt-3">
            {detail.isPending ? (
              <LoadingState lines={2} />
            ) : detail.isError ? (
              <ErrorState
                message="Could not load region detail."
                onRetry={() => detail.refetch()}
              />
            ) : (
              <>
                <div>
                  <p className="mb-1 text-xs font-medium text-muted-foreground">Facts</p>
                  <JsonBlock data={detail.data.facts} />
                </div>
                <div>
                  <p className="mb-1 text-xs font-medium text-muted-foreground">Recommendation</p>
                  <JsonBlock data={detail.data.recommendation} />
                </div>
              </>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
