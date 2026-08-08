import { Button } from "@/components/ui/button";

/** The "error" of the four query states — distinct from "empty"
 * (docs/web_architecture.md §5). `message` should be the actual error (a 503
 * from a missing ANTHROPIC_API_KEY reads differently than a 404), not a
 * generic "something went wrong." */
export function ErrorState({
  title = "Something went wrong",
  message,
  onRetry,
}: {
  title?: string;
  message: string;
  onRetry?: () => void;
}) {
  return (
    <div
      role="alert"
      className="flex flex-col items-center justify-center gap-2 rounded-lg border border-destructive/30 bg-destructive/5 py-16 text-center"
    >
      <p className="text-sm font-medium text-destructive">{title}</p>
      <p className="max-w-sm text-sm text-muted-foreground">{message}</p>
      {onRetry && (
        <Button variant="outline" size="sm" className="mt-2" onClick={onRetry}>
          Retry
        </Button>
      )}
    </div>
  );
}
