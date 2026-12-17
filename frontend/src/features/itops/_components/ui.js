import { useCallback, useEffect, useState } from "react";

export const today = () => new Date().toISOString().slice(0, 10);
export const label = (v) => (v || "").replace(/_/g, " ");

// Choices mirror the Django models (itops/models.py).
export const ASSET_TYPES = [
  ["laptop", "Laptop"], ["desktop", "Desktop"], ["monitor", "Monitor"], ["phone", "Phone"],
  ["charger", "Charger"], ["access_card", "Access card"], ["peripheral", "Peripheral"],
  ["software", "Software licence"], ["other", "Other"],
];
export const RETIRE_REASONS = [
  ["sold", "Sold"], ["donated", "Donated"], ["recycled", "Recycled / e-waste"], ["lost", "Lost"],
  ["stolen", "Stolen"], ["obsolete", "Obsolete"], ["other", "Other"],
];
export const LEAVING_REASONS = [
  ["resigned", "Resigned"], ["contract_ended", "Contract ended"], ["internship_ended", "Internship ended"],
  ["terminated", "Terminated"], ["other", "Other"],
];
export const ISSUE_REASONS = [["new_hire", "New hire"], ["replacement", "Replacement"], ["transfer", "Transfer"], ["other", "Other"]];
export const RETURN_REASONS = [["offboarding", "Offboarding"], ["replaced", "Replaced"], ["transfer", "Transfer"], ["other", "Other"]];
export const Options = ({ list }) => list.map(([value, name]) => <option key={value} value={value}>{name}</option>);

// Empty date boxes become null so the API clears the date instead of rejecting "".
export const clean = (obj) => Object.fromEntries(Object.entries(obj).map(
  ([k, v]) => [k, v === "" && /(_on|_until|_day)$/.test(k) ? null : v]));

// status/priority -> badge colour (see .status in globals.css)
const TONES = {
  assigned: "info", in_progress: "info",
  broken: "bad", high: "bad",
  repair: "warn", open: "warn", medium: "warn",
  resolved: "ok", fixed: "ok", in_stock: "ok", retired: "",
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
  return { data, error, run, reload };
}

export const Alert = ({ text }) => (text ? <div className="banner" role="alert">{text}</div> : null);
