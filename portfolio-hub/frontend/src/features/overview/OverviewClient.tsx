"use client";
import { useEffect, useState } from "react";
import { Shell } from "@/components/layout/Shell";
import { KpiCard } from "@/components/cards/KpiCard";
import { ChartCard } from "@/components/cards/ChartCard";
import { AllocationPie } from "@/components/charts/AllocationPie";
import { PortfolioHistoryLine } from "@/components/charts/PortfolioHistoryLine";
import { api, withCurrency } from "@/lib/api";
import { useCurrency } from "@/lib/currency";
import { fmtMoney, fmtPct, signClass } from "@/lib/format";
import type { PerformanceResponse, PortfolioSummary } from "@/lib/types";

export default function OverviewClient() {
  const currency = useCurrency((s) => s.currency);
  const [summary, setSummary] = useState<PortfolioSummary | null>(null);
  const [perf, setPerf] = useState<PerformanceResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([
      api.get<PortfolioSummary>(withCurrency("/api/v1/portfolio/summary", currency)),
      api.get<PerformanceResponse>(withCurrency("/api/v1/portfolio/performance?range=3M", currency)),
    ])
      .then(([s, p]) => {
        if (!cancelled) {
          setSummary(s);
          setPerf(p);
        }
      })
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [currency]);

  const k = summary?.kpis;
  return (
    <Shell lastSync={k?.last_sync_at ?? null}>
      <div className="flex items-baseline gap-3 mb-5">
        <h1 className="text-xl font-semibold">Overview</h1>
        <span className="text-xs text-text-muted">Display currency: {currency}</span>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-3 mb-5">
        <KpiCard label="NAV" value={fmtMoney(k?.nav, currency)} />
        <KpiCard label="Cash" value={fmtMoney(k?.cash, currency)} />
        <KpiCard
          label="Unrealized P/L"
          tone={(Number(k?.unrealized_pnl ?? 0)) >= 0 ? "pos" : "neg"}
          value={fmtMoney(k?.unrealized_pnl, currency, { signed: true })}
        />
        <KpiCard label="Gross Exposure" value={fmtMoney(k?.gross_exposure, currency)} />
        <KpiCard label="Net Exposure" value={fmtMoney(k?.net_exposure, currency)} />
        <KpiCard label="Margin Used" value={fmtMoney(k?.margin_used, currency)} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4 mb-5">
        <ChartCard title="Broker allocation">
          <AllocationPie slices={summary?.broker_allocation ?? []} ccy={currency} />
        </ChartCard>
        <ChartCard title="Asset class allocation">
          <AllocationPie slices={summary?.asset_class_allocation ?? []} ccy={currency} />
        </ChartCard>
        <ChartCard title="Currency exposure">
          <AllocationPie slices={summary?.currency_allocation ?? []} ccy={currency} />
        </ChartCard>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2">
          <ChartCard title="Portfolio history (3M)">
            <PortfolioHistoryLine series={perf?.series ?? []} ccy={currency} />
          </ChartCard>
        </div>
        <ChartCard title="Top positions">
          <div className="space-y-2">
            {(summary?.top_positions ?? []).map((p) => (
              <div key={`${p.broker}-${p.symbol}-${p.account_id}`} className="flex items-center gap-3 text-sm">
                <span className={p.side === "LONG" ? "pos" : "neg"}>{p.side[0]}</span>
                <span className="font-medium truncate">{p.symbol ?? "—"}</span>
                <span className="text-text-muted truncate flex-1">{p.instrument_name}</span>
                <span className={`num ${signClass(p.market_value.display_amount)}`}>
                  {fmtMoney(p.market_value.display_amount, currency)}
                </span>
                <span className="num text-text-muted text-xs w-12 text-right">{fmtPct(p.weight)}</span>
              </div>
            ))}
            {(summary?.top_positions ?? []).length === 0 ? (
              <div className="text-text-muted text-sm">No positions yet.</div>
            ) : null}
          </div>
        </ChartCard>
      </div>

      {loading ? <div className="mt-4 text-text-muted text-xs">Loading…</div> : null}
    </Shell>
  );
}
