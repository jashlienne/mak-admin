"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiClient, ApiError } from "@/features/calendar/api/ApiClient";

type Asset = {
  id: number;
  tag: string;
  name: string;
  type: string;
  status: string;
};

type Ticket = {
  id: number;
  reporter_name: string;
  asset: number | null;
  asset_tag: string | null;
  category: "hardware" | "software";
  priority: "low" | "medium" | "high";
  status: "open" | "in_progress" | "resolved";
  title: string;
  description: string;
  resolution: string;
  created_at: string;
};

type OverviewUser = {
  id: number;
  name: string;
  assets: Asset[];
  tickets: Ticket[];
};

const client = new ApiClient();
const loginUrl = process.env.NEXT_PUBLIC_LOGIN_URL ?? "http://localhost:8000/admin/";

function messageFor(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}

function SignInNotice() {
  return (
    <div className="card signin">
      <h1>Sign in required</h1>
      <p className="muted">Sign in with an active staff account to access IT Operations.</p>
      <a href={loginUrl} target="_blank" rel="noreferrer">
        <button className="primary">Sign in</button>
      </a>
    </div>
  );
}

function ItOpsHeader({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <header className="header">
      <div className="brand">
        <div className="logo" aria-hidden>IT</div>
        <div>
          <h1>{title}</h1>
          <span className="muted">{subtitle}</span>
        </div>
      </div>
      <nav className="group" aria-label="IT Operations">
        <a href="/admin/calendar"><button>Calendar</button></a>
        <a href="/it/tickets"><button>Tickets</button></a>
        <a href="/it/overview"><button>Overview</button></a>
        <a href="/admin/"><button>Django admin</button></a>
      </nav>
    </header>
  );
}

function TicketList({ tickets }: { tickets: Ticket[] }) {
  if (tickets.length === 0) {
    return <div className="empty"><strong>No tickets yet</strong>Report an issue using the form above.</div>;
  }
  return (
    <div className="scroll">
      <table>
        <thead>
          <tr><th>Ticket</th><th>Category</th><th>Priority</th><th>Status</th><th>Asset</th><th>Reported</th></tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr key={ticket.id}>
              <td><strong>#{ticket.id} {ticket.title}</strong><div className="muted">{ticket.description}</div>{ticket.resolution && <div className="muted">Resolution: {ticket.resolution}</div>}</td>
              <td>{ticket.category}</td>
              <td>{ticket.priority}</td>
              <td>{ticket.status.replace("_", " ")}</td>
              <td>{ticket.asset_tag ?? "—"}</td>
              <td><time dateTime={ticket.created_at}>{new Date(ticket.created_at).toLocaleString()}</time></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function TicketsPage() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [needsSignIn, setNeedsSignIn] = useState(false);

  const reload = useCallback(async () => {
    setLoading(true);
    setError("");
    setNeedsSignIn(false);
    try {
      const [assetRows, ticketRows] = await Promise.all([
        client.get<Asset[]>("/it/assets"),
        client.get<Ticket[]>("/it/tickets"),
      ]);
      setAssets(assetRows);
      setTickets(ticketRows);
    } catch (caught) {
      setError(messageFor(caught));
      setNeedsSignIn(caught instanceof ApiError && (caught.status === 401 || caught.status === 403));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setSaving(true);
    setError("");
    try {
      await client.post<Ticket>("/it/tickets", {
        title: data.get("title"),
        description: data.get("description"),
        category: data.get("category"),
        priority: data.get("priority"),
        asset: data.get("asset") ? Number(data.get("asset")) : null,
      });
      form.reset();
      await reload();
    } catch (caught) {
      setError(messageFor(caught));
    } finally {
      setSaving(false);
    }
  }

  return (
    <main>
      <ItOpsHeader title="IT Operations" subtitle="Report and track support requests" />
      {error && <div className="banner" role="alert">{error}</div>}
      {needsSignIn ? <SignInNotice /> : (
        <>
          <section className="card" style={{ marginBottom: 20 }}>
            <div className="toolbar"><strong>Report an issue</strong></div>
            <form onSubmit={submit} className="dialog-body">
              <label>Title<input name="title" required maxLength={150} /></label>
              <label>Description<textarea name="description" required rows={4} /></label>
              <div className="row">
                <label>Category
                  <select name="category" defaultValue="hardware">
                    <option value="hardware">Hardware</option>
                    <option value="software">Software</option>
                  </select>
                </label>
                <label>Priority
                  <select name="priority" defaultValue="medium">
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                  </select>
                </label>
              </div>
              <label>Related asset
                <select name="asset" defaultValue="">
                  <option value="">No specific asset</option>
                  {assets.map((asset) => <option key={asset.id} value={asset.id}>{asset.tag} — {asset.name}</option>)}
                </select>
              </label>
              <div><button className="primary" disabled={saving}>{saving ? "Submitting…" : "Submit ticket"}</button></div>
            </form>
          </section>
          <section className="card">
            <div className="toolbar"><strong>Tickets</strong><button onClick={() => void reload()} disabled={loading}>Refresh</button></div>
            {loading ? <div className="skeleton" role="progressbar" aria-label="Loading tickets" /> : <TicketList tickets={tickets} />}
          </section>
        </>
      )}
    </main>
  );
}

function OverviewTicket({ ticket, onStatusChange }: { ticket: Ticket; onStatusChange: (ticket: Ticket, status: Ticket["status"]) => void }) {
  return (
    <li>
      <strong>{ticket.title}</strong>{" "}
      <select aria-label={`Status of ticket ${ticket.id}`} value={ticket.status} onChange={(event) => onStatusChange(ticket, event.target.value as Ticket["status"])}>
        <option value="open">Open</option>
        <option value="in_progress">In progress</option>
        <option value="resolved">Resolved</option>
      </select>
      <div className="muted">{ticket.priority} priority · {ticket.category}{ticket.asset_tag ? ` · ${ticket.asset_tag}` : ""}</div>
    </li>
  );
}

export function OverviewPage() {
  const [users, setUsers] = useState<OverviewUser[]>([]);
  const [search, setSearch] = useState("");
  const [onlyProblems, setOnlyProblems] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [needsSignIn, setNeedsSignIn] = useState(false);

  const reload = useCallback(async () => {
    setLoading(true);
    setError("");
    setNeedsSignIn(false);
    try {
      setUsers(await client.get<OverviewUser[]>("/it/overview"));
    } catch (caught) {
      setError(messageFor(caught));
      setNeedsSignIn(caught instanceof ApiError && (caught.status === 401 || caught.status === 403));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  async function setTicketStatus(ticket: Ticket, status: Ticket["status"]) {
    setError("");
    try {
      await client.patch<Ticket>(`/it/tickets/${ticket.id}`, { status });
      await reload();
    } catch (caught) {
      setError(messageFor(caught));
    }
  }

  const shownUsers = users.filter((user) => {
    const text = [user.name, ...user.assets.map((asset) => `${asset.tag} ${asset.name}`)].join(" ").toLowerCase();
    return text.includes(search.toLowerCase()) && (!onlyProblems || user.tickets.length > 0);
  });
  const unresolvedCount = users.reduce((count, user) => count + user.tickets.length, 0);

  return (
    <main>
      <ItOpsHeader title="IT Overview" subtitle={`${unresolvedCount} unresolved tickets across staff`} />
      {error && <div className="banner" role="alert">{error}</div>}
      {needsSignIn ? <SignInNotice /> : (
        <section className="card">
          <div className="toolbar">
            <strong>Employee assets and open tickets</strong>
            <div className="group">
              <input aria-label="Search person or asset" placeholder="Search person or asset" value={search} onChange={(event) => setSearch(event.target.value)} />
              <label style={{ flexDirection: "row", alignItems: "center" }}>
                <input type="checkbox" checked={onlyProblems} onChange={(event) => setOnlyProblems(event.target.checked)} />
                Only people with problems
              </label>
              <button onClick={() => void reload()} disabled={loading}>Refresh</button>
            </div>
          </div>
          {loading ? <div className="skeleton" role="progressbar" aria-label="Loading overview" /> : users.length === 0 ? (
            <div className="empty"><strong>No staff or assets found</strong>Add assets in Django admin.</div>
          ) : shownUsers.length === 0 ? (
            <div className="empty"><strong>No matching employees</strong>Try a different search or filter.</div>
          ) : (
            <div style={{ display: "grid", gap: 12, padding: 14 }}>
              {shownUsers.map((user) => (
                <article className="card" key={user.id} style={{ padding: 16, boxShadow: "none" }}>
                  <h2 style={{ margin: "0 0 12px", fontSize: 16 }}>{user.name}</h2>
                  <div className="row">
                    <section>
                      <strong>Assets ({user.assets.length})</strong>
                      {user.assets.length === 0 ? <p className="muted">No assigned assets</p> : (
                        <ul>{user.assets.map((asset) => <li key={asset.id}>{asset.tag} — {asset.name} <span className="muted">({asset.status.replace("_", " ")})</span></li>)}</ul>
                      )}
                    </section>
                    <section>
                      <strong>Unresolved tickets ({user.tickets.length})</strong>
                      {user.tickets.length === 0 ? <p className="muted">No unresolved tickets</p> : (
                        <ul>{user.tickets.map((ticket) => <OverviewTicket key={ticket.id} ticket={ticket} onStatusChange={setTicketStatus} />)}</ul>
                      )}
                    </section>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      )}
    </main>
  );
}
