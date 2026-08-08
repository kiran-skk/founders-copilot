"use client";

import { motion } from "framer-motion";
import type { ReactNode } from "react";

/**
 * Next.js remounts `template.tsx` on every navigation (unlike `layout.tsx`,
 * which persists) — the one place a per-route transition belongs. Kept to
 * the same restrained vocabulary as the rest of Phase 5d: opacity + a small
 * vertical offset, no scale, no bounce. Respects `prefers-reduced-motion`
 * via the `MotionConfig` in `AppProviders`.
 */
export default function Template({ children }: { children: ReactNode }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.18, ease: "easeOut" }}
    >
      {children}
    </motion.div>
  );
}
