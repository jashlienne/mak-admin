import Link from "next/link";
import ActivityLog from "./_components/ActivityLog";
import ModuleCard from "./_components/ModuleCard";
import Overview from "./_components/Overview";
import Shell from "./_components/Shell";

const MODULES = [
  { href: "/it/helpdesk", mark: "T", name: "Tickets", text: "Take, assign and resolve IT requests." },
  { href: "/it/assets", mark: "A", name: "Assets", text: "Who holds what: issue, return, offboard, replace." },
  { href: "/admin/calendar", mark: "P", name: "Projects", text: "Plan IT work and deadlines on the calendar." },
];

export default function ItOpsHub() {
  return (
    <Shell title="IT admin" subtitle="Pick where you want to work.">
      <div className="modules">{MODULES.map((m) => <ModuleCard key={m.href} {...m} />)}</div>
      <h2>At a glance</h2>
      <Overview />
      <h2>Recent activity</h2>
      <ActivityLog limit={8} compact />
      <p style={{ marginTop: 10 }}><Link href="/it/assets" className="muted">See the full history on the Assets page →</Link></p>
    </Shell>
  );
}
