import { Skeleton } from "@/components/ui/skeleton";

/** The "loading" of the four query states in docs/web_architecture.md §5 —
 * a skeleton, never a blank page. */
export function LoadingState({ lines = 3 }: { lines?: number }) {
  return (
    <div className="flex flex-col gap-3" role="status" aria-label="Loading">
      {Array.from({ length: lines }, (_, i) => (
        <Skeleton key={i} className="h-6 w-full" />
      ))}
    </div>
  );
}
