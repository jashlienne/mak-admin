#!/usr/bin/env bash
# Adds the IT dashboard hub, back buttons and green/orange theme to the itops frontend.
# Save this file in your project root, then run:  bash add_hub.sh
# Existing files are never overwritten. Only /it/page.js is edited (it now renders the hub).
set -euo pipefail
cd "$(git rev-parse --show-toplevel 2>/dev/null || pwd)"
FEAT="frontend/src/features/itops"; APP="frontend/src/app"
[ -d "$FEAT" ] || { echo "Can't find $FEAT. Run this from your project."; exit 1; }

put() {  # write stdin to $1 unless it already exists
  if [ -e "$1" ]; then echo "skip     $1 (exists)"; cat >/dev/null
  else mkdir -p "$(dirname "$1")"; cat > "$1"; echo "created  $1"; fi
}

# Find the route that renders your existing calendar, for the Projects card
CAL="/"
FOUND=$(grep -rlE "features/calendar" "$APP" 2>/dev/null | grep -E "page\.(tsx|jsx|js)$" | grep -v "/it/" | head -1 || true)
if [ -n "$FOUND" ]; then
  CAL=$(dirname "${FOUND#$APP}" | sed -E 's#/\([^/]*\)##g'); [ -z "$CAL" ] || [ "$CAL" = "." ] && CAL="/"
  echo "calendar route: $CAL (from $FOUND)"
else echo "NOTE: couldn't find the calendar route, defaulting to / (edit CALENDAR_HREF in ItOpsHub.js)"; fi

put "$FEAT/hub.module.css" <<'__EOF__'
/* Hub, shell and calendar styles. Colours come from the theme variables on .page */
.back{display:inline-block;margin-bottom:8px;color:var(--muted);text-decoration:none;font-size:13px}
.back:hover{color:var(--accent)}
.modules{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:8px 0}
.module{display:block;text-decoration:none;color:inherit;background:var(--card);border:1px solid var(--line);border-top:3px solid var(--accent);border-radius:10px;padding:16px;transition:transform .15s}
.module:hover{border-top-color:var(--accent2);transform:translateY(-1px)}
.mark{display:inline-flex;width:32px;height:32px;align-items:center;justify-content:center;border-radius:8px;font-weight:700;color:var(--accent);background:color-mix(in srgb,var(--accent) 14%,transparent);margin-bottom:10px}
.module h3{margin:0 0 4px;font-size:16px}
.module p{margin:0 0 10px;color:var(--muted)}
.open{color:var(--accent2);font-weight:600;font-size:13px}
__EOF__
put "$FEAT/_components/Shell.js" <<'__EOF__'
import Link from "next/link";
import h from "../hub.module.css";
import s from "../it.module.css";

// Page frame: optional back link, title, subtitle.
export default function Shell({ title, subtitle, back = true, children }) {
  return (
    <main className={s.page}>
      {back && <Link href="/it" className={h.back}>← Dashboard</Link>}
      <h1>{title}</h1>
      {subtitle && <p className={s.sub}>{subtitle}</p>}
      {children}
    </main>
  );
}
__EOF__
put "$FEAT/_components/ModuleCard.js" <<'__EOF__'
import Link from "next/link";
import h from "../hub.module.css";

export default function ModuleCard({ href, name, text, mark }) {
  return (
    <Link href={href} className={h.module}>
      <span className={h.mark}>{mark}</span>
      <h3>{name}</h3>
      <p>{text}</p>
      <span className={h.open}>Open →</span>
    </Link>
  );
}
__EOF__
put "$FEAT/_components/Tabs.js" <<'__EOF__'
"use client";
import { useState } from "react";
import s from "../it.module.css";

// tabs: [{ key, label, Component }]
export default function Tabs({ tabs }) {
  const [current, setCurrent] = useState(tabs[0].key);
  const Active = tabs.find((t) => t.key === current).Component;
  return (
    <>
      <div className={s.tabs} role="tablist">
        {tabs.map((t) => (
          <button key={t.key} role="tab" aria-selected={current === t.key} className={s.tab}
            onClick={() => setCurrent(t.key)}>{t.label}</button>
        ))}
      </div>
      <Active />
    </>
  );
}
__EOF__
put "$FEAT/ItOpsHub.js" <<'__EOF__'
import ModuleCard from "./_components/ModuleCard";
import Overview from "./_components/Overview";
import Shell from "./_components/Shell";
import h from "./hub.module.css";
import s from "./it.module.css";

// Projects opens your existing staff calendar. Change this if the route is different.
const CALENDAR_HREF = "__CAL__";

const MODULES = [
  { href: "/it/helpdesk", mark: "T", name: "Tickets", text: "Take, assign and resolve IT requests." },
  { href: "/it/assets", mark: "A", name: "Assets", text: "Who holds what: issue, return, offboard, replace." },
  { href: CALENDAR_HREF, mark: "P", name: "Projects", text: "Plan IT work and deadlines on the calendar." },
];

export default function ItOpsHub() {
  return (
    <Shell title="IT admin" subtitle="Pick where you want to work." back={false}>
      <div className={h.modules}>{MODULES.map((m) => <ModuleCard key={m.href} {...m} />)}</div>
      <h2 className={s.h2}>At a glance</h2>
      <Overview />
    </Shell>
  );
}
__EOF__
sed -i "s#__CAL__#$CAL#" "$FEAT/ItOpsHub.js"
put "$APP/it/helpdesk/page.js" <<'__EOF__'
import Shell from "@/features/itops/_components/Shell";
import Tickets from "@/features/itops/_components/Tickets";

export default function Helpdesk() {
  return (
    <Shell title="Tickets" subtitle="Software and hardware requests from staff.">
      <Tickets />
    </Shell>
  );
}
__EOF__
put "$APP/it/assets/page.js" <<'__EOF__'
"use client";
import Assets from "@/features/itops/_components/Assets";
import History from "@/features/itops/_components/History";
import People from "@/features/itops/_components/People";
import Shell from "@/features/itops/_components/Shell";
import Tabs from "@/features/itops/_components/Tabs";

const TABS = [
  { key: "assets", label: "Assets", Component: Assets },
  { key: "people", label: "People", Component: People },
  { key: "history", label: "History", Component: History },
];

export default function AssetManagement() {
  return (
    <Shell title="Assets" subtitle="Issue, return, replace and offboard.">
      <Tabs tabs={TABS} />
    </Shell>
  );
}
__EOF__

# theme: append once
if ! grep -q "theme: green" "$FEAT/it.module.css"; then cat >> "$FEAT/it.module.css" <<'__EOF__'

/* theme: green + orange. Set these to the exact logo colours if they differ. */
.page{--accent:#2f7a55;--accent2:#d9822b;--card:#f6f8f4;--line:#e3e8e0;--warn:#b86a12}
@media (prefers-color-scheme:dark){.page{--accent:#5cc08a;--accent2:#f0a050;--card:#1b211d;--line:#2a332d;--warn:#f0a050}.primary{color:#0f1a13}}
.page::before{content:"";display:block;height:4px;border-radius:4px;margin-bottom:20px;background:linear-gradient(90deg,var(--accent),var(--accent2))}
__EOF__
echo "updated  $FEAT/it.module.css"; else echo "skip     theme (already added)"; fi

# /it now renders the hub instead of the tabbed dashboard
if grep -q "ItOpsDashboard" "$APP/it/page.js"; then
  sed -i "s/ItOpsDashboard/ItOpsHub/g" "$APP/it/page.js"; echo "updated  $APP/it/page.js"
else echo "skip     $APP/it/page.js (already uses the hub, or edit it by hand)"; fi
echo; echo "Done. Restart the dev server if it's running, then open /it"
