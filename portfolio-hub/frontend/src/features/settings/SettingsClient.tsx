"use client";
import { useEffect, useState } from "react";
import { Shell } from "@/components/layout/Shell";
import { api } from "@/lib/api";
import { useCurrency } from "@/lib/currency";
import type { SettingsResponse } from "@/lib/types";

export default function SettingsClient() {
  const [s, setS] = useState<SettingsResponse | null>(null);
  const setCurrency = useCurrency((x) => x.setCurrency);

  useEffect(() => {
    api.get<SettingsResponse>("/api/v1/settings").then(setS).catch(() => setS(null));
  }, []);

  const onPick = async (c: string) => {
    const next = await api.patch<SettingsResponse>("/api/v1/settings", { preferred_display_currency: c });
    setS(next);
    setCurrency(next.preferred_display_currency);
  };

  return (
    <Shell>
      <h1 className="text-xl font-semibold mb-4">Settings</h1>

      <div className="card p-4 mb-4">
        <h2 className="section-title">Display currency</h2>
        <p className="text-sm text-text-muted mb-3">
          Native values stored from brokers are never overwritten. Changing the display currency recomputes
          totals using stored FX rates — historical snapshots remain auditable.
        </p>
        <div className="inline-flex rounded-md border border-border-subtle bg-bg-raised p-0.5">
          {(s?.supported_display_currencies ?? []).map((c) => (
            <button
              key={c}
              onClick={() => onPick(c)}
              className={`px-3 py-1 text-sm rounded ${
                c === s?.preferred_display_currency ? "bg-accent-soft/60 text-accent" : "text-text-muted hover:text-text-primary"
              }`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      <div className="card p-4 mb-4">
        <h2 className="section-title">Data mode</h2>
        <dl className="text-sm grid grid-cols-2 gap-x-3 gap-y-1">
          <dt className="text-text-muted">Overall</dt>
          <dd>{s?.mode}</dd>
          <dt className="text-text-muted">Saxo</dt>
          <dd>{s?.saxo_mode}</dd>
          <dt className="text-text-muted">IG</dt>
          <dd>{s?.ig_mode}</dd>
        </dl>
        <p className="text-xs text-text-muted mt-2">
          To switch a broker from mock to live, set its credentials in your .env and restart the backend.
        </p>
      </div>

      <div className="card p-4">
        <h2 className="section-title">Supported currencies</h2>
        <div className="text-sm">{(s?.supported_display_currencies ?? []).join(", ")}</div>
      </div>
    </Shell>
  );
}
