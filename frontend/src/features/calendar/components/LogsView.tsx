import type { ActivityLog } from "../domain/ActivityLog";
import { EmptyState } from "./EmptyState";

export function LogsView({ logs }: { logs: ActivityLog[] }) {
  if (logs.length === 0) return <EmptyState title="No activity yet" hint="Changes to events will appear here." />;
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr><th>When</th><th>Action</th><th>Event</th><th>By</th><th>Changed</th></tr>
        </thead>
        <tbody>
          {logs.map((log) => (
            <tr key={log.id}>
              <td>{log.when}</td>
              <td><span className={`badge ${log.action}`}>{log.action}</span></td>
              <td>{log.eventTitle}</td>
              <td>{log.actorName}</td>
              <td className="muted">{log.details || "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
