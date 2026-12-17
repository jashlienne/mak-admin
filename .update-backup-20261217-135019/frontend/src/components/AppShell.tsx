"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { ThemeToggle } from "./ThemeToggle";

const DASHBOARD = "/it";

/** One nav for the whole app. `also` lists extra paths that should light up the same item. */
const NAV = [
  { href: DASHBOARD, label: "Dashboard", exact: true },
  { href: "/it/helpdesk", label: "Tickets", also: ["/it/tickets"] },
  { href: "/it/assets", label: "Assets" },
  { href: "/admin/calendar", label: "Projects" },
];

interface Props {
  title: string;
  subtitle?: string;
  /** Right side of the page header (buttons for this page). */
  actions?: ReactNode;
  /** Right side of the top bar (signed-in user). */
  user?: ReactNode;
  children: ReactNode;
}

/**
 * Frame used by EVERY page: top bar (brand, nav, theme toggle), a
 * "Back to dashboard" link on every page except the dashboard, then the page title.
 */
export function AppShell({ title, subtitle, actions, user, children }: Props) {
  const pathname = usePathname() ?? "";
  const isActive = (item: (typeof NAV)[number]) =>
    item.exact
      ? pathname === item.href
      : [item.href, ...(item.also ?? [])].some((p) => pathname === p || pathname.startsWith(`${p}/`));

  return (
    <>
      <header className="topbar">
        <div className="topbar-in">
          <Link href={DASHBOARD} className="brand" aria-label="Mak Admin dashboard">
            <span className="logo" aria-hidden>M</span>
            <span>Mak Admin<small>IT operations</small></span>
          </Link>
          <nav className="nav" aria-label="Main">
            {NAV.map((item) => (
              <Link key={item.href} href={item.href} aria-current={isActive(item) ? "page" : undefined}>
                {item.label}
              </Link>
            ))}
          </nav>
          <div className="user">
            {user}
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main>
        <div className="page-head">
          <div>
            {pathname !== DASHBOARD && <Link href={DASHBOARD} className="back">← Back to dashboard</Link>}
            <h1>{title}</h1>
            {subtitle && <p className="muted">{subtitle}</p>}
          </div>
          {actions && <div className="group">{actions}</div>}
        </div>
        {children}
      </main>
    </>
  );
}
