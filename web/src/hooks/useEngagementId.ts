"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback } from "react";

/**
 * The active engagement ID lives in the URL (`?id=`), not component state or
 * a store (docs/web_architecture.md §3 — URL state). Cross-feature: every
 * page that needs "which engagement is active" reads it the same way.
 */
export function useEngagementId(): {
  engagementId: string | null;
  setEngagementId: (id: string) => void;
  clearEngagementId: () => void;
} {
  const router = useRouter();
  const searchParams = useSearchParams();
  const engagementId = searchParams.get("id");

  const setEngagementId = useCallback(
    (id: string) => {
      const params = new URLSearchParams(searchParams);
      params.set("id", id);
      router.replace(`?${params.toString()}`);
    },
    [router, searchParams],
  );

  const clearEngagementId = useCallback(() => {
    const params = new URLSearchParams(searchParams);
    params.delete("id");
    router.replace(params.size > 0 ? `?${params.toString()}` : "?");
  }, [router, searchParams]);

  return { engagementId, setEngagementId, clearEngagementId };
}
