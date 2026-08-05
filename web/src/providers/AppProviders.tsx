"use client";

import type { ReactNode } from "react";

import { QueryProvider } from "@/providers/QueryProvider";
import { ThemeProvider } from "@/providers/ThemeProvider";

/**
 * The single composition root for every app-wide provider
 * (docs/web_architecture.md). `app/layout.tsx` wires this in and nothing
 * else — adding a future provider means extending this file, not touching
 * the root layout again.
 */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <ThemeProvider>
      <QueryProvider>{children}</QueryProvider>
    </ThemeProvider>
  );
}
