"use client";
import { ReactNode } from "react";

export function KpiCard({
  label,
  value,
  sub,
  tone,
}: {
  label: string;
  value: ReactNode;
  sub?: ReactNode;
  tone?: "pos" | "neg" | "neutral";
}) {
  const toneClass = tone === "pos" ? "pos" : tone === "neg" ? "neg" : "";
  return (
    <div className="card p-4">
      <div className="text-[11px] uppercase tracking-wider text-text-muted">{label}</div>
      <div className={`mt-1 text-2xl font-semibold tabular ${toneClass}`}>{value}</div>
      {sub ? <div className="mt-1 text-xs text-text-muted tabular">{sub}</div> : null}
    </div>
  );
}
