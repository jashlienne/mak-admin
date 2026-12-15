export const VIEWS = ["month", "week", "day", "table", "logs"] as const;
export type View = (typeof VIEWS)[number];

const LABELS: Record<View, string> = { month: "Month", week: "Week", day: "Day", table: "Table", logs: "Logs" };

export function ViewSwitcher({ active, onChange }: { active: View; onChange: (view: View) => void }) {
  return (
    <div className="segmented" role="tablist" aria-label="View">
      {VIEWS.map((view) => (
        <button key={view} role="tab" aria-selected={view === active} onClick={() => onChange(view)}>
          {LABELS[view]}
        </button>
      ))}
    </div>
  );
}