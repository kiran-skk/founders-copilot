"use client";

import { motion } from "framer-motion";
import type { ReactNode } from "react";

/**
 * The one motion primitive for the loading→content moment (Phase 5d),
 * used at every "query resolved, now show the real thing" return branch
 * across the app — deliberately just an opacity fade (no scale, no
 * movement, no easing tricks): restrained, not decorative. Respects
 * `prefers-reduced-motion` for free via the `MotionConfig` wrapping the
 * whole app in `AppProviders`.
 */
export function FadeIn({ children }: { children: ReactNode }) {
  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.15 }}>
      {children}
    </motion.div>
  );
}
