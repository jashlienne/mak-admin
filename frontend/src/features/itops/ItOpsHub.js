import ModuleCard from "./_components/ModuleCard";
import Overview from "./_components/Overview";
import Shell from "./_components/Shell";
import h from "./hub.module.css";
import s from "./it.module.css";

// Projects opens your existing staff calendar. Change this if the route is different.
const CALENDAR_HREF = "/admin/calendar";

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
