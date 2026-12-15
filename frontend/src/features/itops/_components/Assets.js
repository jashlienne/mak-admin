"use client";
import { useState } from "react";
import { api } from "../itopsApi";
import s from "../it.module.css";
import { Alert, label, pill, today, useLoad } from "./ui";

const load = () => Promise.all([api("assets/"), api("people/")]);
const TYPES = ["laptop", "charger", "access_card"];

// Which buttons each status offers: the lifecycle, made visible.
const ACTIONS = {
  in_stock: ["issue", "report"],
  assigned: ["return", "report"],
  broken: ["return", "repair", "fixed", "replace", "writeoff"],
  repair: ["fixed", "replace", "writeoff"],
  retired: [],
};
const BUTTON = {
  issue: "Issue to...", return: "Return", report: "Report broken", repair: "Start repair",
  fixed: "Fixed", replace: "Replace", writeoff: "Write off",
};

export default function Assets() {
  const { data, error, run } = useLoad(load);
  const [type, setType] = useState("");
  const [search, setSearch] = useState("");
  const [panel, setPanel] = useState(null); // { kind, asset }
  const [f, setF] = useState({});

  if (!data) return <Alert text={error} />;
  const [assets, people] = data;
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const open = (kind, asset) => {
    if (kind === "repair") return run(() => api(`incidents/${asset.open_incident}/start_repair/`, { method: "POST" }));
    setF({ date: today(), condition: "good", reason: "other", note: "" });
    setPanel({ kind, asset });
  };

  const submit = (e) => {
    e.preventDefault();
    const { kind, asset: a } = panel;
    const post = (path, body) => api(path, { method: "POST", body });
    run(async () => {
      if (kind === "issue") await post(`assets/${a.id}/issue/`, { user: f.person, issued_on: f.date });
      if (kind === "return") await post(`assets/${a.id}/return/`, { condition: f.condition, reason: f.reason, returned_on: f.date, note: f.note });
      if (kind === "report") await post("incidents/", { asset: a.id, broken_on: f.date, reason: f.note });
      if (kind === "fixed") await post(`incidents/${a.open_incident}/repair/`, { resolved_on: f.date, resolution: f.note });
      if (kind === "replace") await post(`incidents/${a.open_incident}/replace/`, { replacement: f.replacement, resolved_on: f.date, resolution: f.note });
      if (kind === "writeoff") await post(`incidents/${a.open_incident}/write_off/`, { resolved_on: f.date, resolution: f.note });
      setPanel(null);
    });
  };

  const spares = (a) => assets.filter((x) => x.type === a.type && x.status === "in_stock" && x.id !== a.id);
  const shown = assets.filter((a) =>
    a.status !== "retired" && (!type || a.type === type) &&
    `${a.tag} ${a.name} ${a.holder_name || ""}`.toLowerCase().includes(search.toLowerCase()));

  return (
    <>
      <Alert text={error} />
      {panel && (
        <form className={s.form} onSubmit={submit}>
          <b>{BUTTON[panel.kind]}: {panel.asset.tag}</b>
          {panel.kind === "issue" && (
            <select required aria-label="Person" value={f.person || ""} onChange={set("person")}>
              <option value="">Choose a person</option>
              {people.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
          )}
          {panel.kind === "return" && (
            <>
              <select aria-label="Condition" value={f.condition} onChange={set("condition")}>
                <option value="good">Returned in good condition</option>
                <option value="damaged">Returned damaged</option>
              </select>
              <select aria-label="Reason" value={f.reason} onChange={set("reason")}>
                <option value="offboarding">Person is leaving</option>
                <option value="transfer">Moving to someone else</option>
                <option value="other">Other</option>
              </select>
            </>
          )}
          {panel.kind === "replace" && (
            <select required aria-label="Replacement" value={f.replacement || ""} onChange={set("replacement")}>
              <option value="">Choose a replacement from stock</option>
              {spares(panel.asset).map((x) => <option key={x.id} value={x.id}>{x.tag}</option>)}
            </select>
          )}
          <label>{panel.kind === "report" ? "Date broken" : "Date"}{" "}
            <input type="date" required max={today()} value={f.date} onChange={set("date")} /></label>
          {panel.kind !== "issue" && (
            <textarea rows={2} required={panel.kind === "report"} value={f.note} onChange={set("note")}
              placeholder={panel.kind === "report" ? "What happened?" : "Notes (optional)"} />
          )}
          <div className={s.bar}>
            <button className={`${s.btn} ${s.primary}`}>Confirm</button>
            <button type="button" className={s.btn} onClick={() => setPanel(null)}>Cancel</button>
          </div>
        </form>
      )}

      <div className={s.bar}>
        <input placeholder="Search tag, item or person" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select aria-label="Type" value={type} onChange={(e) => setType(e.target.value)}>
          <option value="">All types</option>
          {TYPES.map((t) => <option key={t} value={t}>{label(t)}</option>)}
        </select>
      </div>
      <div className={s.scroll}>
        <table className={s.table}>
          <thead><tr><th>Tag</th><th>Item</th><th>Holder</th><th>Status</th><th>Issued</th><th /></tr></thead>
          <tbody>
            {shown.map((a) => (
              <tr key={a.id}>
                <td>{a.tag}</td><td>{label(a.type)}</td>
                <td>{a.holder_name || <span className={s.muted}>-</span>}</td>
                <td><span className={pill(a.status)}>{label(a.status)}</span></td>
                <td>{a.issued_on || ""}</td>
                <td>
                  {ACTIONS[a.status].filter((k) => k !== "return" || a.holder_name).map((k) => (
                    <button key={k} className={`${s.btn} ${k === "report" || k === "writeoff" ? s.danger : ""}`}
                      onClick={() => open(k, a)}>{BUTTON[k]}</button>
                  ))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
