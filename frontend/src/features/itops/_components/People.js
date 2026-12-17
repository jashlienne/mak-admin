"use client";
import { useState } from "react";
import { api } from "../itopsApi";
import Modal from "./Modal";
import { Alert, LEAVING_REASONS, Options, label, today, useLoad } from "./ui";

const load = () => api("people/");

export default function People() {
  const { data, error, reload } = useLoad(load);
  const [leaver, setLeaver] = useState(null);
  const [conditions, setConditions] = useState({});
  const [deactivate, setDeactivate] = useState(true);
  const [leaving, setLeaving] = useState({});
  const [search, setSearch] = useState("");
  if (!data) return <Alert text={error} />;

  const start = (p) => {
    setLeaver(p);
    setDeactivate(true);
    setConditions(Object.fromEntries(p.assets.map((a) => [a.id, "good"])));
    setLeaving({ reason: "resigned", last_day: today(), returned_on: today(), notes: "" });
  };
  const set = (k) => (e) => setLeaving({ ...leaving, [k]: e.target.value });

  const confirm = async () => {
    await api(`people/${leaver.id}/offboard/`, {
      method: "POST",
      body: { returns: conditions, deactivate, leaving_reason: leaving.reason,
              last_day: leaving.last_day, returned_on: leaving.returned_on, notes: leaving.notes },
    });
    setLeaver(null);
    await reload();
  };

  const rows = data.filter((p) => `${p.name} ${p.email}`.toLowerCase().includes(search.toLowerCase()));

  return (
    <>
      <Alert text={error} />
      {leaver && (
        <Modal title={`Offboard ${leaver.name}`} onClose={() => setLeaver(null)} onSubmit={confirm}
          submitLabel="Confirm offboarding">
          <label>Reason for leaving
            <select value={leaving.reason} onChange={set("reason")}><Options list={LEAVING_REASONS} /></select></label>
          <div className="row">
            <label>Last working day
              <input type="date" required value={leaving.last_day} onChange={set("last_day")} /></label>
            <label>Assets handed back on
              <input type="date" required max={today()} value={leaving.returned_on} onChange={set("returned_on")} /></label>
          </div>
          {leaver.assets.length === 0 && <span className="muted">Holds no assets.</span>}
          {leaver.assets.map((a) => (
            <label key={a.id}>{a.tag} ({label(a.type)})
              <select value={conditions[a.id]} onChange={(e) => setConditions({ ...conditions, [a.id]: e.target.value })}>
                <option value="good">Returned, good</option>
                <option value="damaged">Returned, damaged</option>
              </select>
            </label>
          ))}
          <label>Notes (optional)
            <textarea rows={2} value={leaving.notes} onChange={set("notes")} /></label>
          <label className="check"><input type="checkbox" checked={deactivate} onChange={(e) => setDeactivate(e.target.checked)} /> Deactivate their account</label>
        </Modal>
      )}
      <div className="bar">
        <input placeholder="Search name or email" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      <div className="card scroll">
        <table>
          <thead><tr><th>Person</th><th>Assets</th><th>Open tickets</th><th /></tr></thead>
          <tbody>
            {rows.map((p) => (
              <tr key={p.id}>
                <td>{p.name}<div className="muted">{p.email}</div></td>
                <td>{p.assets.map((a) => <div key={a.id}>{a.tag}</div>)}</td>
                <td>{p.open_tickets}</td>
                <td><div className="actions"><button className="danger" onClick={() => start(p)}>Offboard</button></div></td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan={4} className="muted" style={{ textAlign: "center", padding: 32 }}>No people found.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  );
}
