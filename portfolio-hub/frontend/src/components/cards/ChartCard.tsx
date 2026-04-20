"use client";
import { ReactNode } from "react";

export function ChartCard({
  title,
  children,
  right,
}: {
  title: string;
  children: ReactNode;
  right?: ReactNode;
}) {
  return (
    <div className="card p-4">
      <div className="flex items-center mb-3">
        <h2 className="section-title mb-0">{title}</h2>
        <div className="flex-1" />
        {right}
      </div>
      {children}
    </div>
  );
}
