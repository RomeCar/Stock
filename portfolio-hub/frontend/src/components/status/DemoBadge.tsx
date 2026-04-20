"use client";
export function DemoBadge({ mode }: { mode?: string }) {
  if (mode !== "mock") return null;
  return (
    <span className="badge badge-warn" title="Mock data mode — no live broker credentials configured.">
      Demo data
    </span>
  );
}
