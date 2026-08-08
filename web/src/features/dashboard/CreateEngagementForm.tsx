"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { ErrorState } from "@/components/common/ErrorState";
import { useCreateEngagement } from "@/features/dashboard/useCreateEngagement";

/**
 * The engagement-creation flow (PAGE_AUDIT.md's highest-priority product
 * gap — there was no way to start using the product without an
 * out-of-band UUID pasted in by hand). Deliberately minimal: no templates,
 * no collaboration, no multi-step wizard — company name and founder brief
 * are the two fields `POST /engagements` actually requires, nothing more.
 */
export function CreateEngagementForm({
  onCreated,
}: {
  onCreated: (engagementId: string) => void;
}) {
  const [companyName, setCompanyName] = useState("");
  const [founderBrief, setFounderBrief] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const mutation = useCreateEngagement();

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmedName = companyName.trim();
    const trimmedBrief = founderBrief.trim();
    if (!trimmedName || !trimmedBrief) {
      setValidationError("Company name and founder brief are both required.");
      return;
    }
    setValidationError(null);
    mutation.mutate(
      { company_name: trimmedName, founder_brief: trimmedBrief },
      { onSuccess: (engagement) => onCreated(engagement.engagement_id) },
    );
  };

  const nameMissing = validationError !== null && companyName.trim() === "";
  const briefMissing = validationError !== null && founderBrief.trim() === "";

  return (
    <form onSubmit={handleSubmit} className="flex w-full max-w-md flex-col gap-3 text-left">
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="company-name">
          Company name
          <span aria-hidden className="text-destructive">
            *
          </span>
          <span className="sr-only">(required)</span>
        </Label>
        <Input
          id="company-name"
          placeholder="Ledgerline"
          value={companyName}
          onChange={(event) => setCompanyName(event.target.value)}
          required
          aria-invalid={nameMissing}
          aria-describedby={validationError ? "create-engagement-error" : undefined}
        />
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="founder-brief">
          Founder brief
          <span aria-hidden className="text-destructive">
            *
          </span>
          <span className="sr-only">(required)</span>
        </Label>
        <Textarea
          id="founder-brief"
          placeholder="Describe your product, target customer, and current traction — this is the primary input every agent reasons from."
          value={founderBrief}
          onChange={(event) => setFounderBrief(event.target.value)}
          required
          aria-invalid={briefMissing}
          aria-describedby={validationError ? "create-engagement-error" : undefined}
        />
        <p className="text-xs text-muted-foreground">
          The more specific and evidenced this is, the more confidently the Planner&apos;s agents
          can reason from it.
        </p>
      </div>
      <Button type="submit" disabled={mutation.isPending} className="self-start">
        {mutation.isPending ? "Creating…" : "Create Engagement"}
      </Button>
      {validationError && (
        <p id="create-engagement-error" role="alert" className="text-sm text-destructive">
          {validationError}
        </p>
      )}
      {mutation.isError && (
        <ErrorState
          title="Could not create the engagement"
          message={mutation.error instanceof Error ? mutation.error.message : "Please try again."}
          onRetry={() => mutation.reset()}
        />
      )}
    </form>
  );
}
