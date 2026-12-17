import { useCallback, useEffect, useState } from "react";

export const today = () => new Date().toISOString().slice(0, 10);
export const label = (v) => (v || "").replace(/_/g, " ");

// status/priority -> badge colour (see .status in globals.css)
const TONES = {
  assigned: "info", in_progress: "info",
  broken: "bad", high: "bad",
  repair: "warn", open: "warn", medium: "warn",
  resolved: "ok", fixed: "ok", in_stock: "ok",
};
export const statusClass = (v) => `status ${TONES[v] || ""}`;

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

export const Alert = ({ text }) => (text ? <div className="banner" role="alert">{text}</div> : null);
