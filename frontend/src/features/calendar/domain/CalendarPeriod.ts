import { CalendarMonth } from "./CalendarMonth";

export type PeriodMode = "month" | "week" | "day";

/** The visible period: a month grid, a Monday-start week, or a single day. */
export class CalendarPeriod {
  constructor(readonly mode: PeriodMode, readonly anchor: Date) {}

  get days(): Date[] {
    const a = this.anchor;
    if (this.mode === "month") return new CalendarMonth(a).days;
    if (this.mode === "day") return [new Date(a.getFullYear(), a.getMonth(), a.getDate())];
    const offset = (a.getDay() + 6) % 7;
    return Array.from({ length: 7 }, (_, i) => new Date(a.getFullYear(), a.getMonth(), a.getDate() - offset + i));
  }

  /** Range to fetch; the end is exclusive. */
  get range(): { start: Date; end: Date } {
    const days = this.days;
    const last = days[days.length - 1];
    return { start: days[0], end: new Date(last.getFullYear(), last.getMonth(), last.getDate() + 1) };
  }

  get title(): string {
    if (this.mode === "month") return new CalendarMonth(this.anchor).title;
    if (this.mode === "day") {
      return this.anchor.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
    }
    const days = this.days;
    const short = { day: "numeric", month: "short" } as const;
    return `${days[0].toLocaleDateString("en-GB", short)} – ${days[6].toLocaleDateString("en-GB", { ...short, year: "numeric" })}`;
  }

  shift(steps: number): CalendarPeriod {
    const a = this.anchor;
    const next =
      this.mode === "month" ? new Date(a.getFullYear(), a.getMonth() + steps, 1)
      : this.mode === "week" ? new Date(a.getFullYear(), a.getMonth(), a.getDate() + 7 * steps)
      : new Date(a.getFullYear(), a.getMonth(), a.getDate() + steps);
    return new CalendarPeriod(this.mode, next);
  }
}