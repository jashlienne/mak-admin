export const EVENT_TYPES = ["meeting", "deadline", "leave", "other"] as const;
export type EventType = (typeof EVENT_TYPES)[number];

/** Shape sent by the Django API. */
export interface EventDto {
  id: number;
  title: string;
  description: string;
  event_type: EventType;
  starts_at: string;
  ends_at: string;
  created_by_name: string;
  created_by_groups: string[];
  can_edit: boolean;
}

export type EventInput = Pick<EventDto, "title" | "description" | "event_type" | "starts_at" | "ends_at">;

export class CalendarEvent {
  private constructor(
    readonly id: number,
    readonly title: string,
    readonly description: string,
    readonly type: EventType,
    readonly startsAt: Date,
    readonly endsAt: Date,
    readonly createdBy: string,
    readonly canEdit: boolean,
    readonly createdByGroups: string[]
  ) {}

  static fromDto(dto: EventDto): CalendarEvent {
    return new CalendarEvent(
      dto.id, dto.title, dto.description, dto.event_type,
      new Date(dto.starts_at), new Date(dto.ends_at),
      dto.created_by_name, dto.can_edit,
      dto.created_by_groups
    );
  }

  /** True if any part of the event falls on this day (handles multi-day leave). */
  occursOn(day: Date): boolean {
    const dayStart = new Date(day.getFullYear(), day.getMonth(), day.getDate());
    const nextDay = new Date(day.getFullYear(), day.getMonth(), day.getDate() + 1);
    return this.startsAt < nextDay && this.endsAt >= dayStart;
  }

  get startLabel(): string {
    return CalendarEvent.format(this.startsAt);
  }

  get endLabel(): string {
    return CalendarEvent.format(this.endsAt);
  }

  private static format(date: Date): string {
    return date.toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
  }
}
