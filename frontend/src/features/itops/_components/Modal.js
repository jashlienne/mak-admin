"use client";
import { useEffect, useRef, useState } from "react";

/**
 * A dialog with a form in it. onSubmit may be async: the dialog stays open and shows the
 * error if it throws, and closes itself (via onClose) only when you call it.
 * `extra` renders at the left of the footer (e.g. a Delete button).
 */
export default function Modal({ title, onClose, onSubmit, submitLabel = "Save", extra, children }) {
  const ref = useRef(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { if (!ref.current?.open) ref.current?.showModal(); }, []);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    try { await onSubmit(); } catch (err) { setError(err.message || "Something went wrong."); setBusy(false); }
  };

  return (
    <dialog ref={ref} onClose={onClose} onClick={(e) => { if (e.target === ref.current) onClose(); }}>
      <form onSubmit={submit}>
        <div className="dialog-head">{title}</div>
        <div className="dialog-body">
          {error && <div className="banner" role="alert" style={{ margin: 0 }}>{error}</div>}
          {children}
        </div>
        <div className="dialog-foot">
          {extra && <span className="spacer">{extra}</span>}
          <button type="button" onClick={onClose}>Cancel</button>
          <button className="primary" disabled={busy}>{submitLabel}</button>
        </div>
      </form>
    </dialog>
  );
}
