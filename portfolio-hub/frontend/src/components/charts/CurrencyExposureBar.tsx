"use client";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { AllocationSlice } from "@/lib/types";

export function CurrencyExposureBar({ slices, ccy }: { slices: AllocationSlice[]; ccy: string }) {
  const data = slices.map((s) => ({ name: s.label, value: Number(s.amount) }));
  if (data.length === 0) return <div className="text-text-muted text-sm">No data</div>;
  return (
    <div className="h-56">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="#1e2433" vertical={false} />
          <XAxis dataKey="name" stroke="#565e72" fontSize={11} tickLine={false} />
          <YAxis stroke="#565e72" fontSize={11} tickLine={false} width={60} />
          <Tooltip
            contentStyle={{ background: "#11141b", border: "1px solid #262d40", borderRadius: 6 }}
            formatter={(v: number) => [`${new Intl.NumberFormat().format(Math.round(v))} ${ccy}`, "Exposure"]}
          />
          <Bar dataKey="value" fill="#6aa7ff" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
