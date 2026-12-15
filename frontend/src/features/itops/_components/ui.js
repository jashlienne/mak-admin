import { useCallback, useEffect, useState } from "react";
import s from "../it.module.css";

export const today = () => new Date().toISOString().slice(0, 10);
export const label = (v) => (v || "").replace(/_/g, " ");

const COLOURS = {
  assigned: s.assigned, in_progress: s.assigned, broken: s.broken, high: s.broken,
  repair: s.repair, open: s.repair, medium: s.repair, resolved: s.fixed,
};
export const pill = (v) => `${s.pill} ${COLOURS[v] || ""}`;

// loader must be a stable function (declare it outside the component).
// run(fn) performs a change, then refreshes and shows any error.
export function useLoad(loader) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const reload = useCallback(
    () => loader().then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message)),
    [loader]);
  useEffect(() => { reload(); }, [reload]);
  const run = async (fn) => {
    try { await fn(); await reload(); } catch (e) { setError(e.message); }
  };
  return { data, error, run };
}

export const Alert = ({ text }) => (text ? <div className={s.alert} role="alert">{text}</div> : null);
