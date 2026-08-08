"use client";

import { useEffect } from "react";

import { installGlobalErrorHandlers } from "@/lib/errorReporting";

/**
 * Mounted once in `AppProviders` (Phase 5e) — installs the window-level
 * error/unhandledrejection listeners for the lifetime of the app. Renders
 * nothing; this is a side-effect-only component, same pattern as
 * `WebVitalsReporter`.
 */
export function GlobalErrorListener() {
  useEffect(() => installGlobalErrorHandlers(), []);
  return null;
}
