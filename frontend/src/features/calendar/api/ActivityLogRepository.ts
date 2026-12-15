import { ActivityLog, type ActivityLogDto } from "../domain/ActivityLog";
import { ApiClient } from "./ApiClient";

export class ActivityLogRepository {
  constructor(private readonly client: ApiClient) {}

  async list(): Promise<ActivityLog[]> {
    const rows = await this.client.get<ActivityLogDto[]>("/logs");
    return rows.map(ActivityLog.fromDto);
  }
}
