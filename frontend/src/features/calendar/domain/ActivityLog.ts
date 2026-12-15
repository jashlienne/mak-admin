export interface ActivityLogDto {
  id: number;
  action: "created" | "updated" | "deleted";
  event_title: string;
  actor_name: string;
  changed_fields: string[];
  created_at: string;
}

export class ActivityLog {
  private constructor(private readonly dto: ActivityLogDto) {}

  static fromDto(dto: ActivityLogDto): ActivityLog {
    return new ActivityLog(dto);
  }

  get id(): number {
    return this.dto.id;
  }

  get when(): string {
    return new Date(this.dto.created_at).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
  }

  get action(): ActivityLogDto["action"] {
    return this.dto.action;
  }

  get eventTitle(): string {
    return this.dto.event_title;
  }

  get actorName(): string {
    return this.dto.actor_name;
  }

  get summary(): string {
    return `${this.dto.actor_name} ${this.dto.action} "${this.dto.event_title}"`;
  }

  get details(): string {
    return this.dto.changed_fields.map((field) => field.replaceAll("_", " ")).join(", ");
  }
}
