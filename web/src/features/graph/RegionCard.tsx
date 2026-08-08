"use client";

import { AnimatePresence, motion } from "framer-motion";
import { ChevronRight } from "lucide-react";
import { memo, useState } from "react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { ConfidenceIndicator } from "@/components/common/ConfidenceIndicator";
import { DetailRow } from "@/components/common/DetailRow";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { StructuredDataView } from "@/components/common/StructuredDataView";
import { useRegionDetail } from "@/features/graph/useRegionDetail";
import type { RegionDebugInfo } from "@/types/dto";

/**
 * The information hierarchy a founder actually needs to interpret a
 * region's conclusion, replacing a raw JSON dump of just facts and
 * recommendation (PAGE_AUDIT.md's most severe "AI presentation" finding):
 * Key Findings, Relationships, Recommendation, Risks & Open Questions,
 * Confidence, Supporting Evidence — every section backed by a real field on
 * `AgentOutput`, not invented content.
 *
 * Memoized: GraphView renders one of these per region (up to a handful),
 * each owning its own expand/collapse state — no need to re-render every
 * card when GraphView itself re-renders for a reason unrelated to that
 * specific region's props.
 */
export const RegionCard = memo(function RegionCard({
  engagementId,
  region,
  isStale,
  reads,
}: {
  engagementId: string;
  region: RegionDebugInfo;
  isStale: boolean;
  /** This region's upstream dependencies (capability_graph[region]) — the
   * "Relationships / Dependencies" section. Static declaration, not
   * per-run provenance (see source_versions inside the detail fetch for
   * the versions actually consumed). */
  reads: string[];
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
          <span className="flex items-center gap-1.5 capitalize">
            <motion.span
              animate={{ rotate: expanded ? 90 : 0 }}
              transition={{ duration: 0.15 }}
              className="flex"
            >
              <ChevronRight className="h-3.5 w-3.5" />
            </motion.span>
            {region.region.replaceAll("_", " ")}
          </span>
          {isStale && <StatusBadge status="warning" label="stale" />}
        </CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3 text-sm">
        {region.current === null ? (
          <p className="text-muted-foreground">
            Not available yet — insufficient evidence to produce a result.
          </p>
        ) : (
          <>
            <DetailRow label="Status">
              <StatusBadge status={region.current.record_status} />
            </DetailRow>
            <DetailRow label="Confidence">
              <ConfidenceIndicator confidence={region.current.confidence} compact />
            </DetailRow>
          </>
        )}

        <AnimatePresence initial={false}>
          {expanded && region.current !== null && (
            <motion.div
              key="detail"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.2 }}
              className="overflow-hidden"
            >
          <div className="mt-1 flex flex-col gap-4 border-t pt-3">
            {detail.isPending ? (
              <LoadingState lines={3} />
            ) : detail.isError ? (
              <ErrorState
                message="Could not load region detail."
                onRetry={() => detail.refetch()}
              />
            ) : (
              <>
                <section>
                  <h4 className="mb-1.5 text-xs font-medium text-muted-foreground">
                    Key Findings
                  </h4>
                  <StructuredDataView data={detail.data.facts ?? {}} />
                </section>

                {reads.length > 0 && (
                  <section>
                    <h4 className="mb-1.5 text-xs font-medium text-muted-foreground">
                      Relationships &amp; Dependencies
                    </h4>
                    <div className="flex flex-wrap gap-1">
                      {reads.map((dependency) => (
                        <Badge key={dependency} variant="outline" className="capitalize">
                          {dependency.replaceAll("_", " ")}
                        </Badge>
                      ))}
                    </div>
                  </section>
                )}

                <section>
                  <h4 className="mb-1.5 text-xs font-medium text-muted-foreground">
                    Recommendation
                  </h4>
                  <StructuredDataView data={detail.data.recommendation ?? {}} />
                </section>

                {(detail.data.assumptions.length > 0 ||
                  detail.data.open_questions.length > 0) && (
                  <section>
                    <h4 className="mb-1.5 text-xs font-medium text-muted-foreground">
                      Risks &amp; Open Questions
                    </h4>
                    <div className="flex flex-col gap-2">
                      {detail.data.assumptions.length > 0 && (
                        <div>
                          <p className="mb-0.5 text-xs text-muted-foreground">Assumptions</p>
                          <ul className="list-disc space-y-0.5 pl-4 text-sm">
                            {detail.data.assumptions.map((assumption, index) => (
                              <li key={index}>{assumption}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                      {detail.data.open_questions.length > 0 && (
                        <div>
                          <p className="mb-0.5 text-xs text-muted-foreground">Open questions</p>
                          <ul className="list-disc space-y-0.5 pl-4 text-sm">
                            {detail.data.open_questions.map((question, index) => (
                              <li key={index}>{question}</li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </section>
                )}

                {detail.data.confidence_reason && (
                  <section>
                    <h4 className="mb-1.5 text-xs font-medium text-muted-foreground">
                      Confidence
                    </h4>
                    <ConfidenceIndicator
                      confidence={region.current.confidence}
                      reason={detail.data.confidence_reason}
                    />
                  </section>
                )}

                {detail.data.reasoning.length > 0 && (
                  <section>
                    <h4 className="mb-1.5 text-xs font-medium text-muted-foreground">
                      Supporting Evidence
                    </h4>
                    <div className="flex flex-col gap-2">
                      {detail.data.reasoning.map((step, index) => (
                        <div key={index} className="rounded-md border p-2">
                          <p className="text-sm">{step.statement}</p>
                          {step.evidence.length > 0 && (
                            <ul className="mt-1 list-disc space-y-0.5 pl-4 text-xs text-muted-foreground">
                              {step.evidence.map((item, evidenceIndex) => (
                                <li key={evidenceIndex}>{item}</li>
                              ))}
                            </ul>
                          )}
                        </div>
                      ))}
                    </div>
                  </section>
                )}
              </>
            )}
          </div>
            </motion.div>
          )}
        </AnimatePresence>
      </CardContent>
    </Card>
  );
});
