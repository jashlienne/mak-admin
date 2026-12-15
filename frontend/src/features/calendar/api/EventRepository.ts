import { CalendarEvent, type EventDto, type EventInput } from "../domain/CalendarEvent";
import { ApiClient } from "./ApiClient";

export class EventRepository {
  constructor(private readonly client: ApiClient) {}

  async listBetween(start: Date, end: Date): Promise<CalendarEvent[]> {
    const query = new URLSearchParams({ start: start.toISOString(), end: end.toISOString() });
    const rows = await this.client.get<EventDto[]>(`/events?${query}`);
    return rows.map(CalendarEvent.fromDto);
  }

  async save(input: EventInput, id?: number): Promise<void> {
    if (id === undefined) await this.client.post("/events", input);
    else await this.client.patch(`/events/${id}`, input);
  }

  remove(id: number): Promise<void> {
    return this.client.delete(`/events/${id}`);
  }
}
