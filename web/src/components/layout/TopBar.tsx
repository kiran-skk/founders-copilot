"use client";

import { Menu, Moon, Sun } from "lucide-react";
import { useTheme } from "next-themes";
import { Suspense, useState } from "react";

import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import { Sidebar } from "@/components/layout/Sidebar";

export function TopBar() {
  const { resolvedTheme, setTheme } = useTheme();
  const [navOpen, setNavOpen] = useState(false);

  return (
    <header className="flex h-14 shrink-0 items-center justify-between border-b px-4">
      <div className="flex items-center gap-2">
        {/* Below lg only — the fixed Sidebar in AppShell takes over above
            that width, so this and the drawer it opens are mutually
            exclusive with it, never both mounted-visible at once. */}
        <Button
          variant="ghost"
          size="icon"
          className="size-11 lg:hidden"
          aria-label="Open navigation"
          onClick={() => setNavOpen(true)}
        >
          <Menu className="h-4 w-4" />
        </Button>
        <div className="text-sm text-muted-foreground">AI Operating System for GTM Strategy</div>
      </div>
      <Button
        variant="ghost"
        size="icon"
        className="size-11"
        aria-label={`Switch to ${resolvedTheme === "dark" ? "light" : "dark"} mode`}
        onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
      >
        {/* CSS-only toggle (not JS state): next-themes sets the `dark` class on
            <html> before hydration, so this can never mismatch server/client. */}
        <Sun className="h-4 w-4 dark:hidden" />
        <Moon className="hidden h-4 w-4 dark:block" />
      </Button>
      <Sheet open={navOpen} onOpenChange={setNavOpen}>
        <SheetContent side="left" className="w-64 p-0">
          {/* sr-only: base-ui's Dialog needs an accessible name, but the
              Sidebar's own "Founder's Copilot" heading already serves as
              the visible title — no need to show both. */}
          <SheetTitle className="sr-only">Navigation</SheetTitle>
          <Suspense fallback={null}>
            <Sidebar className="w-full border-r-0" />
          </Suspense>
        </SheetContent>
      </Sheet>
    </header>
  );
}
