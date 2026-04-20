"use client";
import { useEffect, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { DisplayCurrencySelector } from "@/components/currency/DisplayCurrencySelector";
import { DemoBadge } from "@/components/status/DemoBadge";
import { api } from "@/lib/api";
import type { SettingsResponse } from "@/lib/types";
import { fmtDateTime } from "@/lib/format";
import { useCurrency } from "@/lib/currency";

export function Topbar({ lastSync }: { lastSync?: string | null }) {
  const [settings, setSettings] = useState<SettingsResponse | null>(null);
  const [busy, start] = useTransition();
  const router = useRouter();
  const loadFromServer = useCurrency((s) => s.loadFromServer);

  useEffect(() => {
    api.get<SettingsResponse>("/api/v1/settings").then(setSettings).catch(() => setSettings(null));
    loadFromServer();
  }, [loadFromServer]);

  const onResync = () => {
    start(async () => {
      try {
        await api.post("/api/v1/portfolio/resync");
        router.refresh();
      } catch {}
    });
  };

  const onLogout = async () => {
    try {
      await api.post("/api/v1/auth/logout");
    } finally {
      router.push("/login");
    }
  };

  return (
    <header className="h-14 shrink-0 border-b border-border-subtle bg-bg-raised flex items-center px-4 gap-3">
      <div className="text-sm text-text-muted flex items-center gap-2">
        <span>Last sync:</span>
        <span className="text-text-primary tabular">{fmtDateTime(lastSync ?? null)}</span>
        <DemoBadge mode={settings?.mode} />
      </div>
      <div className="flex-1" />
      <DisplayCurrencySelector />
      <button onClick={onResync} disabled={busy} className="btn">
        {busy ? "Syncing…" : "Sync now"}
      </button>
      <button onClick={onLogout} className="btn">Logout</button>
    </header>
  );
}
