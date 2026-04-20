"use client";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";
import type { AllocationSlice } from "@/lib/types";

const PALETTE = [
  "#6aa7ff",
  "#4ade80",
  "#fbbf24",
  "#f87171",
  "#a78bfa",
  "#22d3ee",
  "#f472b6",
  "#94a3b8",
];

export function AllocationPie({ slices, ccy }: { slices: AllocationSlice[]; ccy: string }) {
  const data = slices.map((s) => ({ name: s.label, value: Number(s.amount), weight: s.weight }));
  if (data.length === 0) return <div className="text-text-muted text-sm">No data</div>;
  return (
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie data={data} dataKey="value" nameKey="name" innerRadius={50} outerRadius={80} paddingAngle={2}>
            {data.map((_, i) => (
              <Cell key={i} fill={PALETTE[i % PALETTE.length]} stroke="#0b0d12" strokeWidth={1} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{ background: "#11141b", border: "1px solid #262d40", borderRadius: 6 }}
            formatter={(v: number, _n, item: any) =>
              [`${new Intl.NumberFormat().format(Math.round(v))} ${ccy} (${(item.payload.weight * 100).toFixed(1)}%)`, item.payload.name]
            }
          />
        </PieChart>
      </ResponsiveContainer>
      <div className="grid grid-cols-2 gap-x-3 gap-y-1 mt-1 text-xs">
        {data.map((d, i) => (
          <div key={d.name} className="flex items-center gap-2 text-text-muted">
            <span className="inline-block w-2 h-2 rounded-sm" style={{ background: PALETTE[i % PALETTE.length] }} />
            <span className="truncate text-text-primary">{d.name}</span>
            <span className="ml-auto tabular">{(d.weight * 100).toFixed(1)}%</span>
          </div>
        ))}
      </div>
    </div>
  );
}
