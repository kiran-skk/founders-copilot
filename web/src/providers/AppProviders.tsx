"use client";

import { MotionConfig } from "framer-motion";
import type { ReactNode } from "react";

import { GlobalErrorListener } from "@/providers/GlobalErrorListener";
import { QueryProvider } from "@/providers/QueryProvider";
import { ThemeProvider } from "@/providers/ThemeProvider";
import { WebVitalsReporter } from "@/providers/WebVitalsReporter";

/**
 * The single composition root for every app-wide provider
 * (docs/web_architecture.md). `app/layout.tsx` wires this in and nothing
 * else — adding a future provider means extending this file, not touching
 * the root layout again.
 *
 * `MotionConfig reducedMotion="user"` (Phase 5d) is the one global gate for
 * every `framer-motion` animation added in this phase — it must wrap the
 * app *before* any motion exists, so nothing added later needs its own
 * `prefers-reduced-motion` check.
 */
export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <MotionConfig reducedMotion="user">
      <ThemeProvider>
        <QueryProvider>
          <WebVitalsReporter />
          <GlobalErrorListener />
          {children}
        </QueryProvider>
      </ThemeProvider>
    </MotionConfig>
  );
}
