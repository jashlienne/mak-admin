"use client";
import { useState } from "react";
import { api } from "../itopsApi";
import ActivityLog from "./ActivityLog";
import Modal from "./Modal";
import Tabs from "./Tabs";
import {
  Alert, ISSUE_REASONS, LEAVING_REASONS, Options, RETURN_REASONS, clean, label, statusClass, today, useLoad,
} from "./ui";

// Records here can be corrected: dates, reasons, notes. Every correction is written to the activity log.

const loadLoans = () => api("allocations/");
const loadBreakages = () => api("incidents/");
const loadLeavers = () => api("offboardings/");

function useEdit(initial, path, pick) {
  const [row, setRow] = useState(null);
  const [f, setF] = useState({});
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const start = (r) => { setF(initial(r)); setRow(r); };
  const save = async (reload) => {
    await api(`${path}/${row.id}/`, { method: "PATCH", body: clean(pick(row, f)) });
    setRow(null);
    await reload();
  };
  return { row, f, set, start, save, close: () => setRow(null) };
}

function Loans() {
  const { data, error, reload } = useLoad(loadLoans);
  const ed = useEdit(
    (a) => ({ issued_on: a.issued_on, returned_on: a.returned_on || "", issue_reason: a.issue_reason,
              return_reason: a.return_reason || "other", return_condition: a.return_condition || "good", notes: a.notes }),
    "allocations",
    (a, f) => a.returned_on
      ? f
      : { issued_on: f.issued_on, issue_reason: f.issue_reason, notes: f.notes });
  if (!data) return <Alert text={error} />;
  const { row: a, f, set } = ed;
  return (
    <>
      <Alert text={error} />
      {a && (
        <Modal title={`Correct loan: ${a.asset_tag} to ${a.user_name}`} onClose={ed.close} onSubmit={() => ed.save(reload)}>
          <div className="row">
            <label>Issued on
              <input type="date" required value={f.issued_on} onChange={set("issued_on")} /></label>
            <label>Why issued
              <select value={f.issue_reason} onChange={set("issue_reason")}><Options list={ISSUE_REASONS} /></select></label>
          </div>
          {a.returned_on ? (
            <>
              <div className="row">
                <label>Returned on
                  <input type="date" required value={f.returned_on} onChange={set("returned_on")} /></label>
                <label>Why returned
                  <select value={f.return_reason} onChange={set("return_reason")}><Options list={RETURN_REASONS} /></select></label>
              </div>
              <label>Condition when returned
                <select value={f.return_condition} onChange={set("return_condition")}>
                  <option value="good">Good</option><option value="damaged">Damaged</option>
                </select></label>
            </>
          ) : <span className="muted">Still with {a.user_name}. To close this loan, use Return on the Assets page.</span>}
          <label>Notes
            <textarea rows={2} value={f.notes} onChange={set("notes")} /></label>
        </Modal>
      )}
      <div className="card scroll">
        <table>
          <thead><tr><th>Asset</th><th>Person</th><th>Issued</th><th>Returned</th><th>Why returned</th><th /></tr></thead>
          <tbody>
            {data.map((x) => (
              <tr key={x.id}>
                <td>{x.asset_tag}</td><td>{x.user_name}</td><td className="nowrap">{x.issued_on}</td>
                <td className="nowrap">{x.returned_on || <span className="status info">current</span>}</td>
                <td>{label(x.return_reason)} {x.return_condition === "damaged" && "(damaged)"}</td>
                <td><div className="actions"><button onClick={() => ed.start(x)}>Edit</button></div></td>
              </tr>
            ))}
            {data.length === 0 && <tr><td colSpan={6} className="muted" style={{ textAlign: "center", padding: 32 }}>No loans yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Breakages() {
  const { data, error, reload } = useLoad(loadBreakages);
  const ed = useEdit(
    (i) => ({ broken_on: i.broken_on, reason: i.reason, resolved_on: i.resolved_on || "", resolution: i.resolution }),
    "incidents",
    (i, f) => i.resolved_on ? f : { broken_on: f.broken_on, reason: f.reason });
  if (!data) return <Alert text={error} />;
  const { row: i, f, set } = ed;
  return (
    <>
      <Alert text={error} />
      {i && (
        <Modal title={`Correct breakage: ${i.asset_tag}`} onClose={ed.close} onSubmit={() => ed.save(reload)}>
          <label>Date broken
            <input type="date" required max={today()} value={f.broken_on} onChange={set("broken_on")} /></label>
          <label>What happened
            <textarea rows={2} required value={f.reason} onChange={set("reason")} /></label>
          {i.resolved_on ? (
            <>
              <label>Resolved on
                <input type="date" required value={f.resolved_on} onChange={set("resolved_on")} /></label>
              <label>Resolution notes
                <textarea rows={2} value={f.resolution} onChange={set("resolution")} /></label>
            </>
          ) : <span className="muted">Still open. Close it with Fixed, Replace or Write off on the Assets page.</span>}
        </Modal>
      )}
      <div className="card scroll">
        <table>
          <thead><tr><th>Broke on</th><th>Asset</th><th>Held by</th><th>Reason</th><th>Outcome</th><th /></tr></thead>
          <tbody>
            {data.map((x) => (
              <tr key={x.id}>
                <td className="nowrap">{x.broken_on}</td><td>{x.asset_tag}</td><td>{x.holder_name || "-"}</td><td>{x.reason}</td>
                <td>{x.resolved_on
                  ? <><span className="status ok">{label(x.outcome)}{x.replaced_by_tag && ` by ${x.replaced_by_tag}`}</span><div className="muted">{x.resolved_on}</div></>
                  : <span className={statusClass("broken")}>open</span>}</td>
                <td><div className="actions"><button onClick={() => ed.start(x)}>Edit</button></div></td>
              </tr>
            ))}
            {data.length === 0 && <tr><td colSpan={6} className="muted" style={{ textAlign: "center", padding: 32 }}>No breakages recorded.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Leavers() {
  const { data, error, reload } = useLoad(loadLeavers);
  const ed = useEdit((l) => ({ reason: l.reason, last_day: l.last_day, notes: l.notes }), "offboardings", (l, f) => f);
  if (!data) return <Alert text={error} />;
  const { row: l, f, set } = ed;
  return (
    <>
      <Alert text={error} />
      {l && (
        <Modal title={`Correct leaving details: ${l.user_name}`} onClose={ed.close} onSubmit={() => ed.save(reload)}>
          <label>Reason for leaving
            <select value={f.reason} onChange={set("reason")}><Options list={LEAVING_REASONS} /></select></label>
          <label>Last working day
            <input type="date" required value={f.last_day} onChange={set("last_day")} /></label>
          <label>Notes
            <textarea rows={2} value={f.notes} onChange={set("notes")} /></label>
        </Modal>
      )}
      <div className="card scroll">
        <table>
          <thead><tr><th>Person</th><th>Last day</th><th>Reason</th><th>Notes</th><th /></tr></thead>
          <tbody>
            {data.map((x) => (
              <tr key={x.id}>
                <td>{x.user_name}</td><td className="nowrap">{x.last_day}</td>
                <td>{x.reason_label}</td><td className="muted">{x.notes}</td>
                <td><div className="actions"><button onClick={() => ed.start(x)}>Edit</button></div></td>
              </tr>
            ))}
            {data.length === 0 && <tr><td colSpan={5} className="muted" style={{ textAlign: "center", padding: 32 }}>Nobody has been offboarded yet.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}

const TABS = [
  { key: "activity", label: "Activity log", Component: ActivityLog },
  { key: "loans", label: "Issue & return records", Component: Loans },
  { key: "breakages", label: "Breakage records", Component: Breakages },
  { key: "leavers", label: "Leavers", Component: Leavers },
];

export default function History() {
  return <Tabs tabs={TABS} />;
}
