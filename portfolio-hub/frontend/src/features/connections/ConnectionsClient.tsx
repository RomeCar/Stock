"use client";
import { useEffect, useState, useTransition } from "react";
import { Shell } from "@/components/layout/Shell";
import { StatusBadge } from "@/components/cards/StatusBadge";
import { api } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import type { ConnectionRow } from "@/lib/types";

// Display labels for brokers. The backend identifier stays lowercase
// ("saxo" / "ig" / "ibkr") — this just controls how we render the heading.
const BROKER_LABEL: Record<string, string> = {
  saxo: "Saxo",
  ig: "IG",
  ibkr: "Interactive Brokers",
};

function ConnectionCard({ conn, onChanged }: { conn: ConnectionRow; onChanged: () => void }) {
  const [busy, start] = useTransition();
  const [err, setErr] = useState<string | null>(null);

  const onSync = () =>
    start(async () => {
      setErr(null);
      try {
        await api.post(`/api/v1/connections/${conn.id}/refresh`);
        onChanged();
      } catch (e: any) {
        setErr(e?.message ?? "Sync failed");
      }
    });

  const onConnect = () =>
    start(async () => {
      setErr(null);
      try {
        if (conn.broker === "saxo") {
          const r = await api.post<{ mode: string; authorize_url?: string }>("/api/v1/connections/saxo/start");
          if (r.authorize_url) window.location.href = r.authorize_url;
          else onChanged();
        } else if (conn.broker === "ibkr") {
          // IBKR auth happens in the gateway's own browser flow, not here.
          // We just probe whether the session is alive. The 400 detail
          // surfaces the gateway URL the user needs to open.
          await api.post("/api/v1/connections/ibkr/connect");
          onChanged();
        } else {
          await api.post("/api/v1/connections/ig/connect");
          onChanged();
        }
      } catch (e: any) {
        setErr(e?.message ?? "Connect failed");
      }
    });

  return (
    <div className="card p-4">
      <div className="flex items-center mb-2">
        <h3 className="text-lg font-semibold">{BROKER_LABEL[conn.broker] ?? conn.broker}</h3>
        <span className="ml-2 text-xs text-text-muted">{conn.environment.toUpperCase()}</span>
        <span className="ml-auto"><StatusBadge status={conn.status} /></span>
      </div>
      <div className="text-xs text-text-muted mb-4">
        Mode: <span className="text-text-primary">{conn.mode}</span>
      </div>
      <dl className="text-sm grid grid-cols-2 gap-x-3 gap-y-1 mb-4">
        <dt className="text-text-muted">Last sync</dt>
        <dd className="tabular">{fmtDateTime(conn.last_sync_at)}</dd>
        <dt className="text-text-muted">Last success</dt>
        <dd className="tabular">{fmtDateTime(conn.last_success_at)}</dd>
        <dt className="text-text-muted">Last error</dt>
        <dd className="tabular">{fmtDateTime(conn.last_error_at)}</dd>
      </dl>
      {conn.last_error_message ? (
        <div className="text-xs text-neg bg-neg/10 border border-neg/30 rounded-md p-2 mb-3">
          {conn.last_error_message}
        </div>
      ) : null}
      {err ? <div className="text-xs text-neg mb-2">{err}</div> : null}
      <div className="flex gap-2">
        <button className="btn btn-primary" onClick={onSync} disabled={busy}>
          {busy ? "Syncing…" : "Sync now"}
        </button>
        <button className="btn" onClick={onConnect} disabled={busy}>
          {conn.status === "connected" ? "Reconnect" : "Connect"}
        </button>
      </div>
    </div>
  );
}

export default function ConnectionsClient() {
  const [rows, setRows] = useState<ConnectionRow[]>([]);

  const load = () => api.get<ConnectionRow[]>("/api/v1/connections").then(setRows).catch(() => setRows([]));
  useEffect(() => {
    load();
  }, []);

  return (
    <Shell>
      <h1 className="text-xl font-semibold mb-4">Connections</h1>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {rows.map((c) => (
          <ConnectionCard key={c.id} conn={c} onChanged={load} />
        ))}
      </div>
      {rows.length === 0 ? (
        <div className="text-text-muted text-sm">No broker connections configured yet.</div>
      ) : null}
    </Shell>
  );
}
