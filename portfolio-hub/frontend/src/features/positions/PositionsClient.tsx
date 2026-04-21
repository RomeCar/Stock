"use client";
import { useEffect, useMemo, useState } from "react";
import { Shell } from "@/components/layout/Shell";
import { PositionsTable, ValueMode } from "@/components/tables/PositionsTable";
import { api, withCurrency } from "@/lib/api";
import { useCurrency } from "@/lib/currency";
import type { PositionRow, PositionsResponse } from "@/lib/types";

type Filters = {
  broker: string;
  currency: string;
  asset: string;
  side: string;
  q: string;
};

const EMPTY: Filters = { broker: "", currency: "", asset: "", side: "", q: "" };

export default function PositionsClient() {
  const display = useCurrency((s) => s.currency);
  const [rows, setRows] = useState<PositionRow[]>([]);
  const [filters, setFilters] = useState<Filters>(EMPTY);
  const [mode, setMode] = useState<ValueMode>("both");
  const [drawer, setDrawer] = useState<PositionRow | null>(null);

  useEffect(() => {
    api
      .get<PositionsResponse>(withCurrency("/api/v1/portfolio/positions", display))
      .then((r) => setRows(r.rows))
      .catch(() => setRows([]));
  }, [display]);

  const filtered = useMemo(() => {
    return rows.filter((r) => {
      if (filters.broker && r.broker !== filters.broker) return false;
      if (filters.currency && r.instrument_currency !== filters.currency) return false;
      if (filters.asset && (r.asset_class ?? "") !== filters.asset) return false;
      if (filters.side && r.side !== filters.side) return false;
      if (filters.q) {
        const q = filters.q.toLowerCase();
        const hay = `${r.symbol ?? ""} ${r.instrument_name ?? ""}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });
  }, [rows, filters]);

  const brokers = Array.from(new Set(rows.map((r) => r.broker))).sort();
  const currencies = Array.from(new Set(rows.map((r) => r.instrument_currency))).sort();
  const assets = Array.from(new Set(rows.map((r) => r.asset_class ?? ""))).filter(Boolean).sort();

  return (
    <Shell>
      <div className="flex items-center mb-4">
        <h1 className="text-xl font-semibold">Positions</h1>
        <div className="ml-auto flex items-center gap-2">
          <div className="inline-flex rounded-md border border-border-subtle bg-bg-raised p-0.5 text-xs">
            {(["native", "display", "both"] as ValueMode[]).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`px-2 py-1 rounded ${mode === m ? "bg-accent-soft/60 text-accent" : "text-text-muted"}`}
              >
                {m}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-5 gap-2 mb-3">
        <input
          placeholder="Search symbol or name…"
          value={filters.q}
          onChange={(e) => setFilters({ ...filters, q: e.target.value })}
          className="bg-bg-raised border border-border-subtle rounded-md px-3 py-1.5 text-sm"
        />
        <Select value={filters.broker} onChange={(v) => setFilters({ ...filters, broker: v })} options={["", ...brokers]} placeholder="All brokers" />
        <Select value={filters.currency} onChange={(v) => setFilters({ ...filters, currency: v })} options={["", ...currencies]} placeholder="All currencies" />
        <Select value={filters.asset} onChange={(v) => setFilters({ ...filters, asset: v })} options={["", ...assets]} placeholder="All asset classes" />
        <Select value={filters.side} onChange={(v) => setFilters({ ...filters, side: v })} options={["", "LONG", "SHORT"]} placeholder="All sides" />
      </div>

      <PositionsTable rows={filtered} ccy={display} mode={mode} onSelect={setDrawer} />

      {drawer ? (
        <div
          className="fixed inset-0 bg-black/40 z-40 flex justify-end"
          onClick={() => setDrawer(null)}
        >
          <div className="w-full max-w-lg h-full bg-bg-raised border-l border-border-subtle p-5 overflow-auto" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center mb-3">
              <h2 className="text-lg font-semibold">{drawer.symbol ?? "—"}</h2>
              <button className="ml-auto btn" onClick={() => setDrawer(null)}>Close</button>
            </div>
            <div className="text-sm text-text-muted mb-4">{drawer.instrument_name}</div>
            <pre className="text-[11px] text-text-muted bg-bg-base border border-border-subtle rounded-md p-3 overflow-auto max-h-[70vh]">
{JSON.stringify(drawer.raw ?? {}, null, 2)}
            </pre>
          </div>
        </div>
      ) : null}
    </Shell>
  );
}

function Select({
  value,
  onChange,
  options,
  placeholder,
}: {
  value: string;
  onChange: (v: string) => void;
  options: string[];
  placeholder: string;
}) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="bg-bg-raised border border-border-subtle rounded-md px-3 py-1.5 text-sm"
    >
      {options.map((o) => (
        <option key={o} value={o}>
          {o === "" ? placeholder : o}
        </option>
      ))}
    </select>
  );
}
