"use client";

import { LayoutDashboard, Network, Clock, GitBranch, FileText } from "lucide-react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";

import { cn } from "@/lib/utils";

/**
 * The five pages locked in docs/frontend_architecture.md §3 — nothing more.
 * There is deliberately no separate "Engagement" nav item: Dashboard is the
 * create-and-view-one entry point (that note's §7 explicitly drops a
 * list-all Engagements page for v1).
 */
const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/graph", label: "Strategy Graph", icon: Network },
  { href: "/timeline", label: "Timeline", icon: Clock },
  { href: "/planner", label: "Planner", icon: GitBranch },
  { href: "/report", label: "Report", icon: FileText },
] as const;

export function Sidebar({ className }: { className?: string }) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  // Carrying the active engagement ID across pages via the URL (§3) — each
  // page still owns its own `?id=`, this just avoids re-pasting it on every
  // navigation. No global/cross-page state introduced.
  const id = searchParams.get("id");
  const withId = (href: string) => (id ? `${href}?id=${id}` : href);

  return (
    <nav
      className={cn(
        "flex h-full w-56 shrink-0 flex-col gap-1 border-r bg-sidebar p-3",
        className,
      )}
    >
      <div className="px-2 py-3 text-sm font-semibold text-sidebar-foreground">
        Founder&apos;s Copilot
      </div>
      {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
        const isActive = pathname === href || pathname.startsWith(`${href}/`);
        return (
          <Link
            key={href}
            href={withId(href)}
            aria-current={isActive ? "page" : undefined}
            className={cn(
              // py-2.5, not py-2: this nav also renders inside the mobile
              // Sheet drawer (TopBar.tsx), where it's a touch target —
              // brings it close to the ~44px recommendation without a
              // visible density change on the fixed desktop rail.
              "flex items-center gap-2 rounded-md px-3 py-2.5 text-sm transition-colors",
              isActive
                ? "bg-sidebar-accent text-sidebar-accent-foreground font-medium"
                : "text-sidebar-foreground/80 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
            )}
          >
            <Icon className="h-4 w-4" />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}
