"use client";
import { useState } from "react";
import { api } from "../itopsApi";
import s from "../it.module.css";
import { Alert, label, useLoad } from "./ui";

const load = () => api("people/");

export default function People() {
  const { data, error, run } = useLoad(load);
  const [leaver, setLeaver] = useState(null);
  const [conditions, setConditions] = useState({});
  const [deactivate, setDeactivate] = useState(true);
  if (!data) return <Alert text={error} />;

  const start = (p) => {
    setLeaver(p);
    setDeactivate(true);
    setConditions(Object.fromEntries(p.assets.map((a) => [a.id, "good"])));
  };
  const confirm = (e) => {
    e.preventDefault();
    run(async () => {
      await api(`people/${leaver.id}/offboard/`, { method: "POST", body: { returns: conditions, deactivate } });
      setLeaver(null);
    });
  };

  return (
    <>
      <Alert text={error} />
      {leaver && (
        <form className={s.form} onSubmit={confirm}>
          <b>Offboard {leaver.name}</b>
          {leaver.assets.length === 0 && <span className={s.muted}>Holds no assets.</span>}
          {leaver.assets.map((a) => (
            <label key={a.id}>{a.tag} ({label(a.type)}){" "}
              <select value={conditions[a.id]} onChange={(e) => setConditions({ ...conditions, [a.id]: e.target.value })}>
                <option value="good">Returned, good</option>
                <option value="damaged">Returned, damaged</option>
              </select>
            </label>
          ))}
          <label><input type="checkbox" checked={deactivate} onChange={(e) => setDeactivate(e.target.checked)} /> Deactivate their account</label>
          <div className={s.bar}>
            <button className={`${s.btn} ${s.primary}`}>Confirm offboarding</button>
            <button type="button" className={s.btn} onClick={() => setLeaver(null)}>Cancel</button>
          </div>
        </form>
      )}
      <div className={s.scroll}>
        <table className={s.table}>
          <thead><tr><th>Person</th><th>Assets</th><th>Open tickets</th><th /></tr></thead>
          <tbody>
            {data.map((p) => (
              <tr key={p.id}>
                <td>{p.name}<div className={s.muted}>{p.email}</div></td>
                <td>{p.assets.map((a) => <div key={a.id}>{a.tag}</div>)}</td>
                <td>{p.open_tickets}</td>
                <td><button className={`${s.btn} ${s.danger}`} onClick={() => start(p)}>Offboard</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
