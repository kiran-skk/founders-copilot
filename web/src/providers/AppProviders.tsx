"use client";

import type { ReactNode } from "react";

import { QueryProvider } from "@/providers/QueryProvider";

/**
 * The single composition root for every app-wide provider
 * (docs/web_architecture.md). `app/layout.tsx` wires this in and nothing
 * else — adding a future provider (theme, etc.) means extending this file,
 * not touching the root layout again.
 */
export function AppProviders({ children }: { children: ReactNode }) {
  return <QueryProvider>{children}</QueryProvider>;
}
