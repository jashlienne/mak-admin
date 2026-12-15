/** Immutable month with the 6-week grid around it (weeks start on Monday). */
export class CalendarMonth {
  private readonly first: Date;

  constructor(date: Date = new Date()) {
    this.first = new Date(date.getFullYear(), date.getMonth(), 1);
  }

  get title(): string {
    return this.first.toLocaleString("en-GB", { month: "long", year: "numeric" });
  }

  get days(): Date[] {
    const offset = (this.first.getDay() + 6) % 7;
    return Array.from(
      { length: 42 },
      (_, i) => new Date(this.first.getFullYear(), this.first.getMonth(), 1 - offset + i),
    );
  }

  /** Range covered by the grid; the end is exclusive. */
  get range(): { start: Date; end: Date } {
    const days = this.days;
    const last = days[days.length - 1];
    return {
      start: days[0],
      end: new Date(last.getFullYear(), last.getMonth(), last.getDate() + 1),
    };
  }

  contains(day: Date): boolean {
    return day.getMonth() === this.first.getMonth() && day.getFullYear() === this.first.getFullYear();
  }

  shift(months: number): CalendarMonth {
    return new CalendarMonth(new Date(this.first.getFullYear(), this.first.getMonth() + months, 1));
  }
}
