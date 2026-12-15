import { useState } from "react";
import type { CalendarEvent } from "../domain/CalendarEvent";
import type { CalendarMonth } from "../domain/CalendarMonth";

const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const VISIBLE = 3;

interface Props {
  month: CalendarMonth;
  events: CalendarEvent[];
  onSelectDay: (day: Date) => void;
  onSelectEvent: (event: CalendarEvent) => void;
}

export function CalendarView({ month, events, onSelectDay, onSelectEvent }: Props) {
  const [expanded, setExpanded] = useState<string | null>(null);
  const today = new Date().toDateString();

  return (
    <div className="scroll">
      <div className="grid">
        {WEEKDAYS.map((name) => (
          <div key={name} className="weekday">{name}</div>
        ))}
        {month.days.map((day) => {
          const key = day.toDateString();
          const dayEvents = events.filter((event) => event.occursOn(day));
          const shown = expanded === key ? dayEvents : dayEvents.slice(0, VISIBLE);
          const hidden = dayEvents.length - shown.length;
          const classes = ["day", month.contains(day) ? "" : "outside", key === today ? "today" : ""];
          return (
            <div key={key} className={classes.join(" ")} onClick={() => onSelectDay(day)}>
              <button className="day-number" aria-label={`Add event on ${key}`}>{day.getDate()}</button>
              {shown.map((event) => (
                <button
                  key={event.id}
                  className={`chip type-${event.type}`}
                  title={`${event.title} · ${event.createdBy}`}
                  onClick={(click) => {
                    click.stopPropagation();
                    onSelectEvent(event);
                  }}
                >
                  {event.title}
                </button>
              ))}
              {hidden > 0 && (
                <button className="more" onClick={(click) => { click.stopPropagation(); setExpanded(key); }}>
                  +{hidden} more
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
