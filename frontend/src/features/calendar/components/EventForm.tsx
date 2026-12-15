"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { EVENT_TYPES, type CalendarEvent, type EventInput, type EventType } from "../domain/CalendarEvent";

interface Props {
  event?: CalendarEvent;
  day: Date;
  onSave: (input: EventInput, id?: number) => Promise<void>;
  onDelete: (id: number) => Promise<void>;
  onClose: () => void;
}

/** Value format required by <input type="datetime-local">, in the browser's time zone. */
function toLocalInput(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

function atHour(day: Date, hour: number): Date {
  return new Date(day.getFullYear(), day.getMonth(), day.getDate(), hour);
}

export function EventForm({ event, day, onSave, onDelete, onClose }: Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [title, setTitle] = useState(event?.title ?? "");
  const [type, setType] = useState<EventType>(event?.type ?? "meeting");
  const base = atHour(day, day.getHours() || 9); // a clicked time slot keeps its hour
  const [start, setStart] = useState(toLocalInput(event?.startsAt ?? base));
  const [end, setEnd] = useState(toLocalInput(event?.endsAt ?? new Date(base.getTime() + 3600000)));
  const [description, setDescription] = useState(event?.description ?? "");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const readOnly = event !== undefined && !event.canEdit;

  useEffect(() => {
    if (!dialog.current?.open) dialog.current?.showModal();
  }, []);

  const run = async (action: () => Promise<void>) => {
    setBusy(true);
    setError("");
    try {
      await action();
      onClose();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Something went wrong.");
      setBusy(false);
    }
  };

  const submit = (submitted: FormEvent) => {
    submitted.preventDefault();
    run(() =>
      onSave(
        {
          title,
          description,
          event_type: type,
          starts_at: new Date(start).toISOString(),
          ends_at: new Date(end).toISOString(),
        },
        event?.id,
      ),
    );
  };

  return (
    <dialog ref={dialog} onClose={onClose}>
      <form onSubmit={submit}>
        <div className="dialog-head">{event ? (readOnly ? "Event details" : "Edit event") : "New event"}</div>
        <div className="dialog-body">
          {error && <div className="banner" role="alert">{error}</div>}
          <fieldset disabled={readOnly || busy}>
            <label>Title<input required maxLength={120} autoFocus value={title} onChange={(e) => setTitle(e.target.value)} /></label>
            <label>
              Type
              <select value={type} onChange={(e) => setType(e.target.value as EventType)}>
                {EVENT_TYPES.map((option) => <option key={option} value={option}>{option[0].toUpperCase() + option.slice(1)}</option>)}
              </select>
            </label>
            <div className="row">
              <label>Starts<input required type="datetime-local" value={start} onChange={(e) => setStart(e.target.value)} /></label>
              <label>Ends<input required type="datetime-local" value={end} min={start} onChange={(e) => setEnd(e.target.value)} /></label>
            </div>
            <label>Notes<textarea rows={3} value={description} onChange={(e) => setDescription(e.target.value)} /></label>
          </fieldset>
          {event && (
                      <span className="muted">
                        Created by {event.createdBy}{event.createdByGroups.length > 0 && ` · ${event.createdByGroups.join(", ")}`}
                        {readOnly && ". Only they or a superuser can change it."}
                      </span>
                    )}

        </div>
        <div className="dialog-foot">
          {event?.canEdit && (
            <button type="button" className="danger spacer" disabled={busy}
              onClick={() => window.confirm("Delete this event?") && run(() => onDelete(event.id))}>
              Delete
            </button>
          )}
          <button type="button" onClick={onClose}>Close</button>
          {!readOnly && <button type="submit" className="primary" disabled={busy}>{busy ? "Saving…" : "Save"}</button>}
        </div>
      </form>
    </dialog>
  );
}
