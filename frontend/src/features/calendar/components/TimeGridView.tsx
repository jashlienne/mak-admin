import { useEffect, useRef } from "react";
import type { CalendarEvent } from "../domain/CalendarEvent";
import type { CalendarPeriod } from "../domain/CalendarPeriod";

const HOUR_PX = 52;
const HOURS = Array.from({ length: 24 }, (_, hour) => hour);
const DAY_MS = 86_400_000;

interface Placed {
  event: CalendarEvent;
  top: number;
  height: number;
  lane: number;
  lanes: number;
}

const clock = (date: Date) => date.toLocaleTimeString("en-GB", { hour: "2-digit", minute: "2-digit" });

/** Cuts events to this day and puts overlapping ones side by side. */
function layout(events: CalendarEvent[], day: Date): Placed[] {
  const dayStart = new Date(day.getFullYear(), day.getMonth(), day.getDate()).getTime();
  const dayEnd = dayStart + DAY_MS;
  const items = events
    .filter((e) => e.startsAt.getTime() < dayEnd && (e.endsAt.getTime() > dayStart || e.startsAt.getTime() >= dayStart))
    .map((event) => {
      const from = Math.max(event.startsAt.getTime(), dayStart);
      return { event, from, to: Math.min(Math.max(event.endsAt.getTime(), from + 1_800_000), dayEnd) };
    })
    .sort((a, b) => a.from - b.from || b.to - a.to);

  const laneEnds: number[] = [];
  const placed = items.map(({ event, from, to }) => {
    let lane = laneEnds.findIndex((end) => end <= from);
    if (lane === -1) lane = laneEnds.length;
    laneEnds[lane] = to;
    return {
      event,
      lane,
      top: ((from - dayStart) / 3_600_000) * HOUR_PX,
      height: Math.max(((to - from) / 3_600_000) * HOUR_PX, 24),
    };
  });
  return placed.map((p) => ({ ...p, lanes: laneEnds.length }));
}

interface Props {
  period: CalendarPeriod;
  events: CalendarEvent[];
  onSelectSlot: (start: Date) => void;
  onSelectEvent: (event: CalendarEvent) => void;
}

export function TimeGridView({ period, events, onSelectSlot, onSelectEvent }: Props) {
  const scroller = useRef<HTMLDivElement>(null);
  useEffect(() => {
    scroller.current?.scrollTo({ top: 7.5 * HOUR_PX }); // start the view around 07:30
  }, [period.mode]);

  const days = period.days;
  const now = new Date();
  const columns = `56px repeat(${days.length}, minmax(0, 1fr))`;
  const minWidth = days.length > 1 ? 720 : 0;

  return (
    <div className="tg-scroll" ref={scroller}>
      <div className="tg-head" style={{ gridTemplateColumns: columns, minWidth }}>
        <div />
        {days.map((day) => (
          <div key={day.toISOString()} className={`tg-dayhead ${day.toDateString() === now.toDateString() ? "today" : ""}`}>
            <span>{day.toLocaleDateString("en-GB", { weekday: "short" })}</span>
            <b>{day.getDate()}</b>
          </div>
        ))}
      </div>
      <div className="tg-body" style={{ gridTemplateColumns: columns, minWidth, height: 24 * HOUR_PX }}>
        <div>
          {HOURS.map((hour) => (
            <div key={hour} className="tg-hour" style={{ height: HOUR_PX }}>
              {hour > 0 && <span>{String(hour).padStart(2, "0")}:00</span>}
            </div>
          ))}
        </div>
        {days.map((day) => (
          <div
            key={day.toISOString()}
            className="tg-col"
            onClick={(click) => {
              const top = click.currentTarget.getBoundingClientRect().top;
              const hour = Math.min(23, Math.max(0, Math.floor((click.clientY - top) / HOUR_PX)));
              onSelectSlot(new Date(day.getFullYear(), day.getMonth(), day.getDate(), hour));
            }}
          >
            {HOURS.map((hour) => <div key={hour} className="tg-line" style={{ top: hour * HOUR_PX }} />)}
            {day.toDateString() === now.toDateString() && (
              <div className="tg-now" style={{ top: (now.getHours() + now.getMinutes() / 60) * HOUR_PX }} />
            )}
            {layout(events, day).map(({ event, top, height, lane, lanes }) => (
              <button
                key={event.id}
                className={`tg-event type-${event.type}${height < 44 ? " short" : ""}`}
                style={{ top, height, left: `${(lane / lanes) * 100}%`, width: `calc(${100 / lanes}% - 3px)` }}
                title={`${event.title} · ${clock(event.startsAt)}–${clock(event.endsAt)} · ${event.createdBy}`}
                onClick={(click) => {
                  click.stopPropagation();
                  onSelectEvent(event);
                }}
              >
                <b>{event.title}</b>
                <span>{clock(event.startsAt)}–{clock(event.endsAt)}</span>
              </button>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}