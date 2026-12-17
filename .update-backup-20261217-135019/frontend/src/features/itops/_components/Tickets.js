"use client";
import { useState } from "react";
import { api } from "../itopsApi";
import { Alert, label, statusClass, useLoad } from "./ui";

const load = () => api("tickets/");
const SHOW = {
  active: (t) => t.status !== "resolved",
  resolved: (t) => t.status === "resolved",
  all: () => true,
};
const RANK = { high: 0, medium: 1, low: 2 };

export default function Tickets() {
  const { data, error, run } = useLoad(load);
  const [show, setShow] = useState("active");
  const [resolving, setResolving] = useState(null);
  const [note, setNote] = useState("");

  if (!data) return <Alert text={error} />;
  const act = (id, verb, body) => run(() => api(`tickets/${id}/${verb}/`, { method: "POST", body }));
  const rows = data.filter(SHOW[show]).sort((a, b) => RANK[a.priority] - RANK[b.priority]);

  return (
    <>
      <Alert text={error} />
      <div className="bar">
        <select aria-label="Show" value={show} onChange={(e) => setShow(e.target.value)}>
          <option value="active">Active</option>
          <option value="resolved">Resolved</option>
          <option value="all">All</option>
        </select>
      </div>
      <div className="card scroll">
        <table>
          <thead><tr><th>#</th><th>Issue</th><th>From</th><th>Asset</th><th>Priority</th><th>Status</th><th>Assigned</th><th /></tr></thead>
          <tbody>
            {rows.map((t) => (
              <tr key={t.id}>
                <td>{t.id}</td>
                <td><b>{t.title}</b><div className="muted">{label(t.category)}{t.description && `: ${t.description}`}</div>
                  {t.resolution && <div className="muted">Fix: {t.resolution}</div>}</td>
                <td>{t.reporter_name}</td>
                <td>{t.asset_tag || "-"}</td>
                <td><span className={statusClass(t.priority)}>{t.priority}</span></td>
                <td><span className={statusClass(t.status)}>{label(t.status)}</span></td>
                <td>{t.assignee_name || "-"}</td>
                <td>
                  <div className="actions">
                    {t.status === "open" && <button onClick={() => act(t.id, "claim")}>Take</button>}
                    {t.status === "resolved" ? (
                      <button onClick={() => act(t.id, "reopen")}>Reopen</button>
                    ) : resolving === t.id ? (
                      <>
                        <input placeholder="What fixed it?" value={note} onChange={(e) => setNote(e.target.value)} />
                        <button className="primary"
                          onClick={() => act(t.id, "resolve", { note }).then(() => { setResolving(null); setNote(""); })}>Done</button>
                      </>
                    ) : (
                      <button onClick={() => setResolving(t.id)}>Resolve</button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan={8} className="muted" style={{ textAlign: "center", padding: 32 }}>No tickets here.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}
