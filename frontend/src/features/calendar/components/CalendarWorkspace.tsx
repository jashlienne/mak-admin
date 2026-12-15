"use client";

import { useState } from "react";
import type { CalendarEvent } from "../domain/CalendarEvent";
import { CalendarMonth } from "../domain/CalendarMonth";
import type { PeriodMode } from "../domain/CalendarPeriod";
import { useCalendar } from "../hooks/useCalendar";
import { CalendarView } from "./CalendarView";
import { EventForm } from "./EventForm";
import { LogsView } from "./LogsView";
import { TableView } from "./TableView";
import { ThemeToggle } from "./ThemeToggle";
import { TimeGridView } from "./TimeGridView";
import { ViewSwitcher, type View } from "./ViewSwitcher";

const LOGIN_URL = process.env.NEXT_PUBLIC_LOGIN_URL ?? "http://localhost:8000/admin/";

const modeFor = (view: View): PeriodMode => (view === "week" || view === "day" ? view : "month");

export function CalendarWorkspace() {
  const [view, setView] = useState<View>("month");
  const { period, setAnchor, events, logs, user, error, loading, reload, save, remove } = useCalendar(modeFor(view));
  const [editing, setEditing] = useState<{ day: Date; event?: CalendarEvent } | null>(null);

  if (error?.status === 401 || error?.status === 403) {
    return (
      <main>
        <div className="card signin">
          <h1>Staff Calendar</h1>
          <p className="muted">Sign in with a staff account to continue.</p>
          <div className="group" style={{ justifyContent: "center" }}>
            <a href={LOGIN_URL} target="_blank" rel="noreferrer"><button className="primary">Sign in</button></a>
            <button onClick={reload}>I've signed in, retry</button>
          </div>
        </div>
      </main>
    );
  }

  const openEvent = (event: CalendarEvent) => setEditing({ day: event.startsAt, event });
  const go = (steps: number) => setAnchor(period.shift(steps).anchor);

  return (
    <main>
      <header className="header">
        <div className="brand">
          <div className="logo" aria-hidden>📅</div>
          <div>
            <h1>Staff Calendar</h1>
            <span className="muted">Meetings, deadlines and leave for the whole team</span>
          </div>
        </div>
        <nav className="group" aria-label="IT Operations">
          <a href="/it/tickets"><button>IT Tickets</button></a>
          <a href="/it/overview"><button>IT Overview</button></a>
        </nav>
        <div className="user">
          <div className="who">
            <span>{user.name}</span>
            <div className="pills">
              {user.labels.map((label) => (
                <span key={label} className={`pill ${label === "Superuser" ? "super" : label === "No group" ? "none" : ""}`}>{label}</span>
              ))}
            </div>
          </div>
          <div className="avatar" aria-hidden>{user.initial}</div>
          <ThemeToggle />
        </div>
      </header>

      {error && <div className="banner">{error.message}</div>}

      <section className="card">
        <div className="toolbar">
          <ViewSwitcher active={view} onChange={setView} />
          <div className="group">
            {view !== "logs" && (
              <>
                <button className="icon" aria-label="Previous" onClick={() => go(-1)}>‹</button>
                <span className="period-title">{period.title}</span>
                <button className="icon" aria-label="Next" onClick={() => go(1)}>›</button>
                <button onClick={() => setAnchor(new Date())}>Today</button>
              </>
            )}
            <button className="primary" onClick={() => setEditing({ day: new Date() })}>+ New event</button>
          </div>
        </div>
        {loading ? <div className="skeleton" role="progressbar" aria-label="Loading" /> : <div style={{ height: 3 }} />}

        {view === "month" && (
          <CalendarView
            month={new CalendarMonth(period.anchor)}
            events={events}
            onSelectDay={(day) => setEditing({ day })}
            onSelectEvent={openEvent}
          />
        )}
        {(view === "week" || view === "day") && (
          <TimeGridView period={period} events={events} onSelectSlot={(start) => setEditing({ day: start })} onSelectEvent={openEvent} />
        )}
        {view === "table" && <TableView events={events} onSelectEvent={openEvent} />}
        {view === "logs" && <LogsView logs={logs} />}

        {view !== "logs" && (
          <div className="legend">
            <span><i className="dot meeting" />Meeting</span>
            <span><i className="dot deadline" />Deadline</span>
            <span><i className="dot leave" />Leave</span>
            <span><i className="dot other" />Other</span>
          </div>
        )}
      </section>

      {editing && (
        <EventForm
          key={editing.event?.id ?? "new"}
          event={editing.event}
          day={editing.day}
          onSave={save}
          onDelete={remove}
          onClose={() => setEditing(null)}
        />
      )}
    </main>
  );
}