"use client";
import { useState } from "react";
import { api } from "../itopsApi";
import Modal from "./Modal";
import { ASSET_TYPES, Alert, Options, RETIRE_REASONS, clean, label, statusClass, today, useLoad } from "./ui";

const load = () => Promise.all([api("assets/"), api("people/")]);

// Which buttons each status offers: the lifecycle, made visible.
const ACTIONS = {
  in_stock: ["issue", "report", "retire"],
  assigned: ["return", "report"],
  broken: ["return", "repair", "fixed", "replace", "writeoff"],
  repair: ["fixed", "replace", "writeoff"],
  retired: [],
};
const BUTTON = {
  issue: "Issue to...", return: "Return", report: "Report broken", repair: "Start repair",
  fixed: "Fixed", replace: "Replace", writeoff: "Write off", retire: "Retire",
};
const TITLE = { ...BUTTON, report: "Report broken", issue: "Issue" };
const BLANK = { tag: "", name: "", type: "laptop", serial_number: "", purchased_on: "", warranty_until: "", notes: "" };

export default function Assets() {
  const { data, error, run, reload } = useLoad(load);
  const [type, setType] = useState("");
  const [search, setSearch] = useState("");
  const [showRetired, setShowRetired] = useState(false);
  const [panel, setPanel] = useState(null); // { kind, asset } for workflow actions
  const [editing, setEditing] = useState(null); // asset being edited, or "new"
  const [f, setF] = useState({});

  if (!data) return <Alert text={error} />;
  const [assets, people] = data;
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const open = (kind, asset) => {
    if (kind === "repair") return run(() => api(`incidents/${asset.open_incident}/start_repair/`, { method: "POST" }));
    setF({ date: today(), condition: "good", reason: "other", note: "" });
    setPanel({ kind, asset });
  };

  const submit = () => {
    const { kind, asset: a } = panel;
    const post = (path, body) => api(path, { method: "POST", body });
    return (async () => {
      if (kind === "issue") await post(`assets/${a.id}/issue/`, { user: f.person, issued_on: f.date });
      if (kind === "return") await post(`assets/${a.id}/return/`, { condition: f.condition, reason: f.reason, returned_on: f.date, note: f.note });
      if (kind === "report") await post("incidents/", { asset: a.id, broken_on: f.date, reason: f.note });
      if (kind === "fixed") await post(`incidents/${a.open_incident}/repair/`, { resolved_on: f.date, resolution: f.note });
      if (kind === "replace") await post(`incidents/${a.open_incident}/replace/`, { replacement: f.replacement, resolved_on: f.date, resolution: f.note });
      if (kind === "writeoff") await post(`incidents/${a.open_incident}/write_off/`, { resolved_on: f.date, resolution: f.note });
      if (kind === "retire") await post(`assets/${a.id}/retire/`, { retired_on: f.date, reason: f.reason, note: f.note });
      setPanel(null);
      await reload();
    })();
  };

  const startEdit = (asset) => {
    setF(asset === "new" ? BLANK : Object.fromEntries(Object.keys(BLANK).map((k) => [k, asset[k] ?? ""])));
    setEditing(asset);
  };
  // Throws on failure so the dialog can show the message and stay open.
  const saveAsset = async () => {
    const body = clean(f);
    if (editing === "new") await api("assets/", { method: "POST", body });
    else await api(`assets/${editing.id}/`, { method: "PATCH", body });
    setEditing(null);
    await reload();
  };
  const deleteAsset = async () => {
    if (!confirm(`Delete ${editing.tag}? Only possible if it has no history. This can't be undone.`)) return;
    await api(`assets/${editing.id}/`, { method: "DELETE" });
    setEditing(null);
    await reload();
  };

  const spares = (a) => assets.filter((x) => x.type === a.type && x.status === "in_stock" && x.id !== a.id);
  const shown = assets.filter((a) =>
    (showRetired || a.status !== "retired") && (!type || a.type === type) &&
    `${a.tag} ${a.name} ${a.holder_name || ""}`.toLowerCase().includes(search.toLowerCase()));
  const retiredCount = assets.filter((a) => a.status === "retired").length;

  return (
    <>
      <Alert text={error} />

      {panel && (
        <Modal title={`${TITLE[panel.kind]}: ${panel.asset.tag}`} onClose={() => setPanel(null)}
          onSubmit={submit} submitLabel="Confirm">
          {panel.kind === "issue" && (
            <label>Person
              <select required value={f.person || ""} onChange={set("person")}>
                <option value="">Choose a person</option>
                {people.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select></label>
          )}
          {panel.kind === "return" && (
            <div className="row">
              <label>Condition
                <select value={f.condition} onChange={set("condition")}>
                  <option value="good">Returned in good condition</option>
                  <option value="damaged">Returned damaged</option>
                </select></label>
              <label>Reason
                <select value={f.reason} onChange={set("reason")}>
                  <option value="offboarding">Person is leaving</option>
                  <option value="transfer">Moving to someone else</option>
                  <option value="other">Other</option>
                </select></label>
            </div>
          )}
          {panel.kind === "retire" && (
            <label>Why is it leaving the fleet?
              <select value={f.reason} onChange={set("reason")}><Options list={RETIRE_REASONS} /></select></label>
          )}
          {panel.kind === "replace" && (
            <label>Replacement
              <select required value={f.replacement || ""} onChange={set("replacement")}>
                <option value="">Choose a replacement from stock</option>
                {spares(panel.asset).map((x) => <option key={x.id} value={x.id}>{x.tag}</option>)}
              </select></label>
          )}
          <label>{{ report: "Date broken", retire: "Date retired" }[panel.kind] || "Date"}
            <input type="date" required max={today()} value={f.date} onChange={set("date")} /></label>
          {panel.kind !== "issue" && (
            <label>{panel.kind === "report" ? "What happened?" : "Notes (optional)"}
              <textarea rows={2} required={panel.kind === "report"} value={f.note} onChange={set("note")} /></label>
          )}
        </Modal>
      )}

      {editing && (
        <Modal title={editing === "new" ? "Add asset" : `Edit ${editing.tag}`} onClose={() => setEditing(null)}
          onSubmit={saveAsset} submitLabel={editing === "new" ? "Add asset" : "Save changes"}
          extra={editing !== "new" && <button type="button" className="danger" onClick={() => deleteAsset().catch((e) => alert(e.message))}>Delete</button>}>
          <div className="row">
            <label>Asset tag
              <input required value={f.tag} onChange={set("tag")} placeholder="e.g. LAPT-26H69G3" /></label>
            <label>Type
              <select value={f.type} onChange={set("type")}><Options list={ASSET_TYPES} /></select></label>
          </div>
          <label>Name / model
            <input required value={f.name} onChange={set("name")} placeholder="e.g. Dell Latitude 5420" /></label>
          <label>Serial number
            <input value={f.serial_number} onChange={set("serial_number")} /></label>
          <div className="row">
            <label>Purchased on
              <input type="date" value={f.purchased_on} onChange={set("purchased_on")} /></label>
            <label>Warranty until
              <input type="date" value={f.warranty_until} onChange={set("warranty_until")} /></label>
          </div>
          <label>Notes
            <textarea rows={2} value={f.notes} onChange={set("notes")} /></label>
        </Modal>
      )}

      <div className="bar">
        <input placeholder="Search tag, item or person" value={search} onChange={(e) => setSearch(e.target.value)} />
        <select aria-label="Type" value={type} onChange={(e) => setType(e.target.value)}>
          <option value="">All types</option>
          <Options list={ASSET_TYPES} />
        </select>
        <label className="check">
          <input type="checkbox" checked={showRetired} onChange={(e) => setShowRetired(e.target.checked)} />
          Show retired ({retiredCount})
        </label>
        <button className="primary" style={{ marginLeft: "auto" }} onClick={() => startEdit("new")}>+ Add asset</button>
      </div>
      <div className="card scroll">
        <table>
          <thead><tr><th>Tag</th><th>Item</th><th>Holder</th><th>Status</th><th>Issued</th><th /></tr></thead>
          <tbody>
            {shown.map((a) => (
              <tr key={a.id}>
                <td><b>{a.tag}</b>{a.name && a.name !== a.tag && <div className="muted">{a.name}</div>}</td>
                <td>{label(a.type)}</td>
                <td>{a.holder_name || <span className="muted">-</span>}</td>
                <td>
                  <span className={statusClass(a.status)}>{label(a.status)}</span>
                  {a.status === "retired" && (
                    <div className="muted">{label(a.retired_reason)}{a.retired_on && ` · ${a.retired_on}`}</div>
                  )}
                </td>
                <td>{a.issued_on || ""}</td>
                <td>
                  <div className="actions">
                    {ACTIONS[a.status].filter((k) => k !== "return" || a.holder_name).map((k) => (
                      <button key={k} className={k === "report" || k === "writeoff" || k === "retire" ? "danger" : undefined}
                        onClick={() => open(k, a)}>{BUTTON[k]}</button>
                    ))}
                    <button onClick={() => startEdit(a)}>Edit</button>
                  </div>
                </td>
              </tr>
            ))}
            {shown.length === 0 && (
              <tr><td colSpan={6} className="muted" style={{ textAlign: "center", padding: 32 }}>
                No assets match. Use “+ Add asset” to add one.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </>
  );
}
