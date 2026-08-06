"use client";

import { useMutation } from "@tanstack/react-query";

import { createEngagement } from "@/lib/api";
import type { CreateEngagementRequest } from "@/types/dto";

/**
 * POST /engagements — the engagement-creation flow (PAGE_AUDIT.md's biggest
 * product gap: there was no way to start using the product without an
 * out-of-band UUID). No cache invalidation needed on success — this creates
 * a brand new engagement ID, not a change to an existing one anything is
 * already querying.
 */
export function useCreateEngagement() {
  return useMutation({
    mutationFn: (request: CreateEngagementRequest) => createEngagement(request),
  });
}
