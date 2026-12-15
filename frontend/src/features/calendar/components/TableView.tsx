import type { CalendarEvent } from "../domain/CalendarEvent";
import { EmptyState } from "./EmptyState";

interface Props {
  events: CalendarEvent[];
  onSelectEvent: (event: CalendarEvent) => void;
}

export function TableView({ events, onSelectEvent }: Props) {
  if (events.length === 0) return <EmptyState title="No events in this period" hint="Use New event to add one." />;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr><th>Title</th><th>Type</th><th>Starts</th><th>Ends</th><th>Created by</th><th>Group</th></tr>
        </thead>
        <tbody>
          {events.map((event) => (
            <tr key={event.id}>
              <td><button className="link" onClick={() => onSelectEvent(event)}>{event.title}</button></td>
              <td><span className={`chip badge type-${event.type}`}>{event.type}</span></td>
              <td>{event.startLabel}</td>
              <td>{event.endLabel}</td>
              <td>{event.createdBy}</td>
              <td>{event.createdByGroups.map((group) => <span key={group} className="pill">{group}</span>)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}