"use client";
export function StatusBadge({ status }: { status: string }) {
  const s = status.toLowerCase();
  const cls =
    s === "connected"
      ? "badge-ok"
      : s === "error" || s === "expired" || s === "disconnected"
      ? "badge-err"
      : "badge-warn";
  return <span className={`badge ${cls}`}>{status}</span>;
}
