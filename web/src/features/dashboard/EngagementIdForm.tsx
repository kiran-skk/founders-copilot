"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

/**
 * There's no `POST /engagements` creation flow yet (out of scope for
 * Phase B.3, docs/frontend_architecture.md never listed a list-all
 * endpoint either) — pasting a known engagement ID is the narrow, honest
 * way to exercise `GET /engagements/{id}` until that flow exists.
 */
export function EngagementIdForm({ onSubmit }: { onSubmit: (id: string) => void }) {
  const [value, setValue] = useState("");

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = value.trim();
    if (trimmed) {
      onSubmit(trimmed);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="flex w-full max-w-sm flex-col gap-2">
      <Label htmlFor="engagement-id">
        Engagement ID
        <span aria-hidden className="text-destructive">
          *
        </span>
        <span className="sr-only">(required)</span>
      </Label>
      <div className="flex gap-2">
        <Input
          id="engagement-id"
          placeholder="00000000-0000-0000-0000-000000000000"
          value={value}
          onChange={(event) => setValue(event.target.value)}
          required
        />
        <Button type="submit">Load</Button>
      </div>
    </form>
  );
}
