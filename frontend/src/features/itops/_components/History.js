"use client";
import { api } from "../itopsApi";
import s from "../it.module.css";
import { Alert, label, pill, useLoad } from "./ui";

const load = () => Promise.all([api("allocations/"), api("incidents/")]);

export default function History() {
  const { data, error } = useLoad(load);
  if (!data) return <Alert text={error} />;
  const [allocations, incidents] = data;
  return (
    <>
      <Alert text={error} />
      <h2 className={s.h2}>Allocations</h2>
      <div className={s.scroll}>
        <table className={s.table}>
          <thead><tr><th>Asset</th><th>Person</th><th>Issued</th><th>Returned</th><th>Why returned</th></tr></thead>
          <tbody>
            {allocations.map((a) => (
              <tr key={a.id}>
                <td>{a.asset_tag}</td><td>{a.user_name}</td><td>{a.issued_on}</td>
                <td>{a.returned_on || <span className={`${s.pill} ${s.assigned}`}>current</span>}</td>
                <td>{label(a.return_reason)} {a.return_condition === "damaged" && "(damaged)"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2 className={s.h2}>Breakages</h2>
      <div className={s.scroll}>
        <table className={s.table}>
          <thead><tr><th>Broke on</th><th>Asset</th><th>Held by</th><th>Reason</th><th>Outcome</th></tr></thead>
          <tbody>
            {incidents.map((i) => (
              <tr key={i.id}>
                <td>{i.broken_on}</td><td>{i.asset_tag}</td><td>{i.holder_name || "-"}</td><td>{i.reason}</td>
                <td>{i.resolved_on
                  ? <span className={`${s.pill} ${s.fixed}`}>{label(i.outcome)}{i.replaced_by_tag && ` by ${i.replaced_by_tag}`}</span>
                  : <span className={pill("broken")}>open</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
