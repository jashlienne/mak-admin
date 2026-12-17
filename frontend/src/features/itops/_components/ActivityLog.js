"use client";
import { useCallback, useState } from "react";
import { api } from "../itopsApi";
import { Alert, label, useLoad } from "./ui";

const CATEGORIES = [
  ["", "Everything"], ["asset", "Assets"], ["loan", "Issue / return"],
  ["breakage", "Breakages"], ["person", "People"], ["ticket", "Tickets"],
];
const TONE = { asset: "info", loan: "ok", breakage: "bad", person: "warn", ticket: "" };
const NAME = Object.fromEntries(CATEGORIES);
const nice = (v) => (v == null || v === "" ? "(empty)" : v);

// The small print under each entry: what changed, why, notes.
function Details({ d }) {
  const bits = [];
  for (const [k, [from, to]] of Object.entries(d.changes || {})) bits.push(`${label(k)}: ${nice(from)} → ${nice(to)}`);
  for (const k of ["date", "last_day", "reason", "condition", "replacement", "note", "fix"]) if (d[k]) bits.push(`${label(k)}: ${d[k]}`);
  if (d.assets?.length) bits.push(`Assets: ${d.assets.join(", ")}`);
  if (d.account_deactivated) bits.push("Account deactivated");
  return bits.length ? <div className="muted">{bits.join("  ·  ")}</div> : null;
}

const when = (e) => {
  const at = new Date(e.at);
  // Entries imported from before the log existed only know the day.
  return e.details?.backfilled
    ? at.toLocaleDateString([], { dateStyle: "medium" })
    : at.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
};

// limit: how many entries to fetch. compact: no filters (used on the dashboard).
export default function ActivityLog({ limit = 500, compact = false }) {
  const load = useCallback(() => api(`history/?limit=${limit}`), [limit]);
  const { data, error } = useLoad(load);
  const [category, setCategory] = useState("");
  const [search, setSearch] = useState("");
  if (!data) return <Alert text={error} />;

  const q = search.toLowerCase();
  const rows = data.filter((e) =>
    (!category || e.category === category) &&
    (!q || `${e.summary} ${e.asset_tag} ${e.person_name} ${e.actor_name}`.toLowerCase().includes(q)));

  return (
    <>
      <Alert text={error} />
      {!compact && (
        <div className="bar">
          <input placeholder="Search tag, person or action" value={search} onChange={(e) => setSearch(e.target.value)} />
          <select aria-label="Category" value={category} onChange={(e) => setCategory(e.target.value)}>
            {CATEGORIES.map(([k, name]) => <option key={k} value={k}>{name}</option>)}
          </select>
          <span className="muted" style={{ alignSelf: "center" }}>{rows.length} entr{rows.length === 1 ? "y" : "ies"}</span>
        </div>
      )}
      <div className="card scroll">
        <table>
          <thead><tr><th>When</th><th>Type</th><th>What happened</th>{!compact && <th>By</th>}</tr></thead>
          <tbody>
            {rows.map((e) => (
              <tr key={e.id}>
                <td className="nowrap muted">{when(e)}</td>
                <td><span className={`status ${TONE[e.category] || ""}`}>{NAME[e.category] || e.category}</span></td>
                <td>{e.summary}<Details d={e.details || {}} /></td>
                {!compact && <td>{e.actor_name || <span className="muted">{e.details?.backfilled ? "imported" : "-"}</span>}</td>}
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan={compact ? 3 : 4} className="muted" style={{ textAlign: "center", padding: 32 }}>Nothing recorded yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}
