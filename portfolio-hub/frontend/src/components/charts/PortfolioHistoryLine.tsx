"use client";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PerformancePoint } from "@/lib/types";

export function PortfolioHistoryLine({
  series,
  ccy,
}: {
  series: PerformancePoint[];
  ccy: string;
}) {
  const data = series.map((p) => ({
    t: new Date(p.t).toLocaleDateString(),
    nav: Number(p.nav),
  }));
  if (data.length === 0) return <div className="text-text-muted text-sm">No snapshots yet.</div>;
  return (
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="nav" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#6aa7ff" stopOpacity={0.4} />
              <stop offset="100%" stopColor="#6aa7ff" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="#1e2433" vertical={false} />
          <XAxis dataKey="t" stroke="#565e72" fontSize={11} tickLine={false} />
          <YAxis stroke="#565e72" fontSize={11} tickLine={false} width={60} />
          <Tooltip
            contentStyle={{ background: "#11141b", border: "1px solid #262d40", borderRadius: 6 }}
            formatter={(v: number) => [`${new Intl.NumberFormat().format(Math.round(v))} ${ccy}`, "NAV"]}
          />
          <Area type="monotone" dataKey="nav" stroke="#6aa7ff" fill="url(#nav)" strokeWidth={1.5} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
