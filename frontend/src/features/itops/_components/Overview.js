"use client";
import { api } from "../itopsApi";
import s from "../it.module.css";
import { Alert, label, useLoad } from "./ui";

const load = () => api("dashboard/");
const TITLES = { laptop: "Laptops", charger: "Chargers", access_card: "Access cards" };

function StockCard({ title, d }) {
  return (
    <div className={s.card}>
      <h3>{title}</h3>
      <div className={s.big}>{d.total}</div>
      <div className={s.break}>
        <span><b>{d.assigned}</b> in use</span>
        <span><b>{d.in_stock}</b> in stock</span>
        <span style={d.broken + d.repair ? { color: "var(--bad)" } : null}>
          <b>{d.broken + d.repair}</b> broken or in repair
        </span>
      </div>
    </div>
  );
}

export default function Overview() {
  const { data, error } = useLoad(load);
  if (!data) return <Alert text={error} />;
  const t = data.tickets;
  return (
    <>
      <Alert text={error} />
      <div className={s.cards}>
        {Object.keys(TITLES).map((k) => <StockCard key={k} title={TITLES[k]} d={data.inventory[k]} />)}
        <div className={s.card}>
          <h3>Ticket queue</h3>
          <div className={s.big}>{t.open + t.in_progress}</div>
          <div className={s.break}>
            <span><b>{t.open}</b> new</span>
            <span><b>{t.in_progress}</b> in progress</span>
            <span style={t.high ? { color: "var(--bad)" } : null}><b>{t.high}</b> high priority</span>
          </div>
        </div>
      </div>

      <h2 className={s.h2}>Open breakages</h2>
      {data.open_incidents.length === 0 ? <p className={s.muted}>Nothing broken right now.</p> : (
        <div className={s.scroll}>
          <table className={s.table}>
            <thead><tr><th>Asset</th><th>Held by</th><th>Broke on</th><th>Reason</th></tr></thead>
            <tbody>
              {data.open_incidents.map((i) => (
                <tr key={i.id}><td>{i.asset_tag}</td><td>{i.holder || "-"}</td><td>{i.broken_on}</td><td>{i.reason}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h2 className={s.h2}>Who breaks what</h2>
      {data.breakages_by_person.length === 0 ? <p className={s.muted}>No breakages recorded.</p> : (
        <table className={s.table}>
          <thead><tr><th>Person</th><th>Laptops</th><th>Chargers</th><th>Other</th><th>Total</th></tr></thead>
          <tbody>
            {data.breakages_by_person.map((p) => (
              <tr key={p.name}><td>{p.name}</td><td>{p.laptop}</td><td>{p.charger}</td><td>{p.other}</td><td><b>{p.total}</b></td></tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  );
}
