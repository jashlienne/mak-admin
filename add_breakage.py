#!/usr/bin/env python3
"""Adds breakage tracking, charger assets and the new IT dashboard to the itops module.

Run from your project root:
    python add_breakage.py <path to itops app> <path to Next.js app folder>
e.g.
    python add_breakage.py backend/itops frontend

It only adds to your files and never overwrites an existing page. If an edit can't be
matched, that file is left untouched and the script says so. Commit first so you can
`git diff` the result.
"""
import sys
from pathlib import Path


def edit(path, pairs=(), append="", marker=""):
    if not path.exists():
        print(f"MISSING  {path}")
        return
    text = path.read_text()
    for old, new in pairs:
        if new in text:
            continue  # already applied
        if text.count(old) != 1:
            print(f"FAILED   {path}: expected text not found, file left unchanged")
            return
        text = text.replace(old, new)
    if append and marker not in text:
        text += append
    if text == path.read_text():
        print(f"SKIPPED  {path} (already up to date)")
    else:
        path.write_text(text)
        print(f"UPDATED  {path}")


def create(path, content):
    if path.exists():
        print(f"SKIPPED  {path} (already exists)")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    print(f"CREATED  {path}")


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    app, web = Path(sys.argv[1]), Path(sys.argv[2])
    edit(app / "models.py", pairs=[
            (r'''        PERIPHERAL = "peripheral", "Peripheral"
''',
             r'''        CHARGER = "charger", "Charger"
        ACCESS_CARD = "access_card", "Access card"
        PERIPHERAL = "peripheral", "Peripheral"
'''),
            (r'''        REPAIR = "repair", "In repair"
''',
             r'''        BROKEN = "broken", "Broken"
        REPAIR = "repair", "In repair"
''')],
         append=r'''

class Incident(models.Model):
    """A breakage. holder = who had the asset when it broke."""
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="incidents")
    holder = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="it_incidents",
    )
    broken_on = models.DateField()
    reason = models.TextField()
    resolved_on = models.DateField(null=True, blank=True)
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-broken_on", "-id"]

    def __str__(self):
        return f"{self.asset.tag} broke on {self.broken_on}"
''',
         marker=r'''class Incident''')
    edit(app / "serializers.py", pairs=[
            (r'''from rest_framework import serializers

from .models import Asset, Ticket


class AssetSerializer(serializers.ModelSerializer):
    class Meta:
        model = Asset
        fields = "__all__"


''',
             r'''from datetime import date

from django.db import transaction
from rest_framework import serializers

from .models import Asset, Incident, Ticket


def person(user):
    return (user.get_full_name() or user.get_username()) if user else None


class AssetSerializer(serializers.ModelSerializer):
    holder_name = serializers.SerializerMethodField()

    class Meta:
        model = Asset
        fields = "__all__"

    def get_holder_name(self, obj):
        return person(obj.assigned_to)


class IncidentSerializer(serializers.ModelSerializer):
    asset_tag = serializers.CharField(source="asset.tag", read_only=True)
    asset_type = serializers.CharField(source="asset.type", read_only=True)
    holder_name = serializers.SerializerMethodField()

    class Meta:
        model = Incident
        fields = "__all__"
        read_only_fields = ["holder"]

    def get_holder_name(self, obj):
        return person(obj.holder)

    def validate_broken_on(self, value):
        if value > date.today():
            raise serializers.ValidationError("Date can't be in the future.")
        return value

    def validate_asset(self, asset):
        if asset.incidents.filter(resolved_on__isnull=True).exists():
            raise serializers.ValidationError("This asset already has an open breakage.")
        return asset

    @transaction.atomic
    def create(self, data):
        asset = data["asset"]
        incident = Incident.objects.create(holder=asset.assigned_to, **data)
        asset.status = Asset.Status.BROKEN
        asset.save(update_fields=["status"])
        return incident

    @transaction.atomic
    def update(self, instance, data):
        data.pop("asset", None)  # resolving only; the asset can't be swapped
        incident = super().update(instance, data)
        asset = incident.asset
        if incident.resolved_on and asset.status == Asset.Status.BROKEN:
            asset.status = Asset.Status.ASSIGNED if asset.assigned_to_id else Asset.Status.IN_STOCK
            asset.save(update_fields=["status"])
        return incident


''')])
    edit(app / "views.py", pairs=[
            (r'''from .models import Asset, Ticket
from .serializers import AssetSerializer, TicketSerializer''',
             r'''from .models import Asset, Incident, Ticket
from .serializers import AssetSerializer, IncidentSerializer, TicketSerializer, person''')],
         append=r'''

class IncidentViewSet(mixins.ListModelMixin, mixins.CreateModelMixin,
                      mixins.UpdateModelMixin, viewsets.GenericViewSet):
    serializer_class = IncidentSerializer
    permission_classes = [permissions.IsAdminUser]
    pagination_class = None
    queryset = Incident.objects.select_related("asset", "holder")


class StatsView(APIView):
    permission_classes = [permissions.IsAdminUser]

    def get(self, request):
        inventory = {
            t: {"total": 0, "assigned": 0, "in_stock": 0, "broken": 0, "repair": 0}
            for t in ("laptop", "charger", "access_card")
        }
        for a in Asset.objects.exclude(status="retired").values("type", "status"):
            if a["type"] in inventory:
                inventory[a["type"]]["total"] += 1
                inventory[a["type"]][a["status"]] += 1

        people = {}
        for i in Incident.objects.select_related("holder", "asset"):
            key = i.holder_id or 0
            row = people.setdefault(key, {"name": person(i.holder) or "Unassigned",
                                          "laptop": 0, "charger": 0, "other": 0, "total": 0})
            row[i.asset.type if i.asset.type in ("laptop", "charger") else "other"] += 1
            row["total"] += 1

        return Response({
            "inventory": inventory,
            "open_incidents": Incident.objects.filter(resolved_on__isnull=True).count(),
            "breakages_by_person": sorted(people.values(), key=lambda r: -r["total"]),
        })
''',
         marker=r'''class IncidentViewSet''')
    edit(app / "urls.py", pairs=[
            (r'''from .views import AssetViewSet, OverviewView, TicketViewSet''',
             r'''from .views import AssetViewSet, IncidentViewSet, OverviewView, StatsView, TicketViewSet'''),
            (r'''router.register("tickets"''',
             r'''router.register("incidents", IncidentViewSet, basename="it-incident")
router.register("tickets"'''),
            (r'''    path("overview/", OverviewView.as_view()),''',
             r'''    path("overview/", OverviewView.as_view()),
    path("stats/", StatsView.as_view()),''')])
    edit(app / "admin.py", pairs=[
            (r'''from .models import Asset, Ticket''',
             r'''from .models import Asset, Incident, Ticket''')],
         append=r'''

@admin.register(Incident)
class IncidentAdmin(admin.ModelAdmin):
    list_display = ("asset", "holder", "broken_on", "resolved_on")
    list_filter = ("asset__type",)
    search_fields = ("asset__tag", "holder__username", "reason")
''',
         marker=r'''class IncidentAdmin''')
    edit(app / "management" / "commands" / "import_assets.py", pairs=[
            (r'''            self.save(r["Laptop / Asset ID"], "laptop", "Laptop", None, None, note)
            self.save(self.card(r["Access Card"]), "other", "Access card", None, None, note)''',
             r'''            self.save(r["Laptop / Asset ID"], "laptop", "Laptop", None, None, note)
            self.save(self.charger_tag(r["Laptop / Asset ID"]), "charger", "Laptop charger",
                      None, None, note, serial=r["Laptop Charger / Asset Serial No."])
            self.save(self.card(r["Access Card"]), "access_card", "Access card", None, None, note)'''),
            (r'''            extras = (f"Charger: {clean_id(r['Laptop Charger / Asset Serial No.'])}. "
                      f"Also issued: {text(r['Other Company-Issued Equipment'])}.")
            self.save(r["Laptop / Asset ID"], "laptop", "Laptop", user, issued, extras)
            self.save(self.card(r["Access Card"]), "other", "Access card", user, issued, "")''',
             r'''            extras = f"Also issued: {text(r['Other Company-Issued Equipment'])}."
            self.save(r["Laptop / Asset ID"], "laptop", "Laptop", user, issued, extras)
            self.save(self.charger_tag(r["Laptop / Asset ID"]), "charger", "Laptop charger",
                      user, issued, "", serial=r["Laptop Charger / Asset Serial No."])
            self.save(self.card(r["Access Card"]), "access_card", "Access card", user, issued, "")'''),
            (r'''    def card(self, value):''',
             r'''    def charger_tag(self, laptop_id):
        # The sheet's charger "serial" is the same for everyone, so tag by laptop
        return f"CHG-{clean_id(laptop_id)}" if clean_id(laptop_id) else ""

    def card(self, value):'''),
            (r'''def save(self, tag, kind, name, user, issued, note):''',
             r'''def save(self, tag, kind, name, user, issued, note, serial=""):'''),
            (r'''        asset.type, asset.name = kind, name
''',
             r'''        asset.type, asset.name = kind, name
        asset.serial_number = clean_id(serial)
''')])
    create(web / "app" / "it" / "it.module.css", r'''.page{--card:#f6f7f9;--line:#e2e5ea;--text:#1a1d23;--muted:#667085;--accent:#2f5bea;--bad:#c0362c;--warn:#a96a00;--ok:#2f855a;
  max-width:1100px;margin:0 auto;padding:24px 16px 64px;color:var(--text);font-family:system-ui,-apple-system,sans-serif;font-size:14px}
@media (prefers-color-scheme:dark){.page{--card:#1d2026;--line:#2b2f37;--text:#e8eaee;--muted:#9aa3b2;--accent:#7a9bff;--bad:#ff7b72;--warn:#e3b341;--ok:#56d364}}
.page h1{font-size:22px;margin:0 0 4px}
.sub{color:var(--muted);margin:0 0 20px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin-bottom:20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.card h3{margin:0;font-size:12px;font-weight:600;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
.big{font-size:32px;font-weight:700;margin:4px 0}
.break{display:flex;gap:10px;flex-wrap:wrap;color:var(--muted);font-size:13px}
.break b{color:var(--text)}
.alert{background:color-mix(in srgb,var(--bad) 12%,transparent);border:1px solid var(--bad);color:var(--bad);border-radius:8px;padding:8px 12px;margin-bottom:12px}
.tabs{display:flex;gap:4px;border-bottom:1px solid var(--line);margin-bottom:16px}
.tab{background:none;border:0;border-bottom:2px solid transparent;padding:8px 14px;cursor:pointer;color:var(--muted);font:inherit}
.tab[aria-selected="true"]{color:var(--text);border-bottom-color:var(--accent);font-weight:600}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.page input,.page select,.page textarea{font:inherit;padding:6px 10px;border:1px solid var(--line);border-radius:6px;background:transparent;color:inherit}
.page textarea{width:100%;box-sizing:border-box}
.btn{font:inherit;padding:6px 12px;border-radius:6px;border:1px solid var(--line);background:transparent;color:inherit;cursor:pointer}
.primary{background:var(--accent);border-color:var(--accent);color:#fff}
.danger{color:var(--bad);border-color:var(--bad)}
.scroll{overflow-x:auto}
.table{width:100%;border-collapse:collapse}
.table th{text-align:left;font-size:12px;color:var(--muted);font-weight:600;padding:8px;border-bottom:1px solid var(--line)}
.table td{padding:8px;border-bottom:1px solid var(--line);vertical-align:top}
.pill{display:inline-block;padding:2px 8px;border-radius:99px;font-size:12px;border:1px solid var(--line)}
.assigned{color:var(--accent);border-color:var(--accent)}
.broken{color:var(--bad);border-color:var(--bad)}
.repair{color:var(--warn);border-color:var(--warn)}
.fixed{color:var(--ok);border-color:var(--ok)}
.form{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin-bottom:16px;display:grid;gap:8px;max-width:520px}
.muted{color:var(--muted)}
.h2{font-size:15px;margin:20px 0 8px}
''')
    create(web / "app" / "it" / "dashboard" / "page.js", r'''"use client";
import { useEffect, useState } from "react";
import { api } from "../../../lib/itops";
import s from "../it.module.css";

const today = () => new Date().toISOString().slice(0, 10);
const LABEL = { laptop: "Laptops", charger: "Chargers", access_card: "Access cards" };
const pill = (status) => `${s.pill} ${s[status] || ""}`;

function StatCard({ title, d }) {
  return (
    <div className={s.card}>
      <h3>{title}</h3>
      <div className={s.big}>{d.total}</div>
      <div className={s.break}>
        <span><b>{d.assigned}</b> in use</span>
        <span><b>{d.in_stock}</b> in stock</span>
        <span style={d.broken ? { color: "var(--bad)" } : null}><b>{d.broken}</b> broken</span>
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [data, setData] = useState(null);
  const [tab, setTab] = useState("assets");
  const [type, setType] = useState("");
  const [search, setSearch] = useState("");
  const [reporting, setReporting] = useState(null);
  const [form, setForm] = useState({ broken_on: today(), reason: "" });
  const [fixing, setFixing] = useState(null);
  const [fixNote, setFixNote] = useState("");
  const [error, setError] = useState("");

  const load = () =>
    Promise.all([api("stats/"), api("assets/"), api("incidents/"), api("overview/")])
      .then(([stats, assets, incidents, people]) => setData({ stats, assets, incidents, people }))
      .catch((e) => setError(e.message));
  useEffect(() => { load(); }, []);

  async function run(fn) {
    try { await fn(); setError(""); await load(); } catch (e) { setError(e.message); }
  }

  const report = (e) => {
    e.preventDefault();
    run(async () => {
      await api("incidents/", { method: "POST", body: { asset: reporting.id, ...form } });
      setReporting(null);
      setForm({ broken_on: today(), reason: "" });
    });
  };
  const markFixed = (id) =>
    run(async () => {
      await api(`incidents/${id}/`, { method: "PATCH", body: { resolved_on: today(), resolution: fixNote } });
      setFixing(null);
      setFixNote("");
    });
  const setTicket = (id, status) => run(() => api(`tickets/${id}/`, { method: "PATCH", body: { status } }));

  if (!data) return <main className={s.page}>{error ? <div className={s.alert}>{error}</div> : "Loading..."}</main>;
  const { stats, assets, incidents, people } = data;

  const q = search.toLowerCase();
  const shown = assets.filter((a) =>
    a.status !== "retired" && (!type || a.type === type) &&
    `${a.tag} ${a.name} ${a.holder_name || ""}`.toLowerCase().includes(q));
  const openTickets = people.reduce((n, p) => n + p.tickets.length, 0);

  return (
    <main className={s.page}>
      <h1>IT dashboard</h1>
      <p className={s.sub}>{stats.open_incidents} open breakages · {openTickets} unresolved tickets</p>
      {error && <div className={s.alert} role="alert">{error}</div>}

      <div className={s.cards}>
        {Object.keys(LABEL).map((k) => <StatCard key={k} title={LABEL[k]} d={stats.inventory[k]} />)}
      </div>

      <div className={s.tabs} role="tablist">
        {[["assets", "Assets"], ["breakages", "Breakages"], ["people", "People & tickets"]].map(([k, label]) => (
          <button key={k} role="tab" aria-selected={tab === k} className={s.tab} onClick={() => setTab(k)}>{label}</button>
        ))}
      </div>

      {tab === "assets" && (
        <>
          {reporting && (
            <form className={s.form} onSubmit={report}>
              <b>Report broken: {reporting.tag} ({reporting.holder_name || "in stock"})</b>
              <label>Date broken <input type="date" required max={today()} value={form.broken_on}
                onChange={(e) => setForm({ ...form, broken_on: e.target.value })} /></label>
              <textarea required rows={3} placeholder="What happened?" value={form.reason}
                onChange={(e) => setForm({ ...form, reason: e.target.value })} />
              <div className={s.bar}>
                <button className={`${s.btn} ${s.primary}`}>Save</button>
                <button type="button" className={s.btn} onClick={() => setReporting(null)}>Cancel</button>
              </div>
            </form>
          )}
          <div className={s.bar}>
            <input placeholder="Search tag, item or person" value={search} onChange={(e) => setSearch(e.target.value)} />
            <select aria-label="Type" value={type} onChange={(e) => setType(e.target.value)}>
              <option value="">All types</option>
              {Object.entries(LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </div>
          <div className={s.scroll}>
            <table className={s.table}>
              <thead><tr><th>Tag</th><th>Item</th><th>Holder</th><th>Status</th><th>Issued</th><th /></tr></thead>
              <tbody>
                {shown.map((a) => (
                  <tr key={a.id}>
                    <td>{a.tag}</td><td>{a.name}</td>
                    <td>{a.holder_name || <span className={s.muted}>-</span>}</td>
                    <td><span className={pill(a.status)}>{a.status.replace("_", " ")}</span></td>
                    <td>{a.issued_on || ""}</td>
                    <td>{a.status !== "broken" && (
                      <button className={`${s.btn} ${s.danger}`} onClick={() => setReporting(a)}>Report broken</button>)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "breakages" && (
        <>
          <h2 className={s.h2}>Who breaks what</h2>
          {stats.breakages_by_person.length === 0 ? <p className={s.muted}>No breakages recorded.</p> : (
            <table className={s.table}>
              <thead><tr><th>Person</th><th>Laptops</th><th>Chargers</th><th>Other</th><th>Total</th></tr></thead>
              <tbody>
                {stats.breakages_by_person.map((p) => (
                  <tr key={p.name}><td>{p.name}</td><td>{p.laptop}</td><td>{p.charger}</td><td>{p.other}</td><td><b>{p.total}</b></td></tr>
                ))}
              </tbody>
            </table>
          )}
          <h2 className={s.h2}>Log</h2>
          <div className={s.scroll}>
            <table className={s.table}>
              <thead><tr><th>Broke on</th><th>Asset</th><th>Held by</th><th>Reason</th><th>Status</th></tr></thead>
              <tbody>
                {incidents.map((i) => (
                  <tr key={i.id}>
                    <td>{i.broken_on}</td><td>{i.asset_tag}</td><td>{i.holder_name || "-"}</td><td>{i.reason}</td>
                    <td>
                      {i.resolved_on ? (
                        <span className={`${s.pill} ${s.fixed}`}>fixed {i.resolved_on}</span>
                      ) : fixing === i.id ? (
                        <div className={s.bar}>
                          <input placeholder="What was done?" value={fixNote} onChange={(e) => setFixNote(e.target.value)} />
                          <button className={`${s.btn} ${s.primary}`} onClick={() => markFixed(i.id)}>Done</button>
                        </div>
                      ) : (
                        <button className={s.btn} onClick={() => setFixing(i.id)}>Mark fixed</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "people" && (
        <div className={s.scroll}>
          <table className={s.table}>
            <thead><tr><th>Person</th><th>Assets</th><th>Open tickets</th></tr></thead>
            <tbody>
              {people.filter((p) => p.assets.length || p.tickets.length).map((p) => (
                <tr key={p.id}>
                  <td>{p.name}</td>
                  <td>{p.assets.map((a) => <div key={a.id}>{a.tag}</div>)}</td>
                  <td>
                    {p.tickets.map((t) => (
                      <div key={t.id}>
                        [{t.priority}] {t.title}{" "}
                        <select aria-label={`Status of ticket ${t.id}`} value={t.status}
                          onChange={(e) => setTicket(t.id, e.target.value)}>
                          <option value="open">Open</option>
                          <option value="in_progress">In progress</option>
                          <option value="resolved">Resolved</option>
                        </select>
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
''')
    print("\nNext: python manage.py makemigrations itops && python manage.py migrate")
    print("Then open /it/dashboard")


main()