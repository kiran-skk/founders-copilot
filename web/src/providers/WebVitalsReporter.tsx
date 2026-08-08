"use client";

import { useReportWebVitals } from "next/web-vitals";

/**
 * Phase 5c: the only Core Web Vitals visibility this app has — logs to the
 * console in development so regressions are visible locally. Deliberately
 * not wired to an external analytics/error-tracking vendor (Vercel
 * Analytics, Sentry, etc.) without confirming that choice with the user
 * first — same principle applied elsewhere in this phase.
 */
export function WebVitalsReporter() {
  useReportWebVitals((metric) => {
    if (process.env.NODE_ENV === "development") {
      console.info(`[web-vitals] ${metric.name}`, Math.round(metric.value), metric);
    }
  });

  return null;
}
