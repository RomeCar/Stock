"use client";
import { useCurrency } from "@/lib/currency";

export function DisplayCurrencySelector() {
  const currency = useCurrency((s) => s.currency);
  const supported = useCurrency((s) => s.supported);
  const setCurrency = useCurrency((s) => s.setCurrency);
  // Render nothing until the backend tells us which currencies are supported.
  // Keeps the topbar from briefly showing a list that disagrees with the server.
  if (supported.length === 0) return null;
  return (
    <div className="inline-flex items-center rounded-md border border-border-subtle bg-bg-raised p-0.5">
      {supported.map((c) => (
        <button
          key={c}
          type="button"
          onClick={() => setCurrency(c)}
          className={`px-2.5 py-1 text-xs rounded ${
            c === currency
              ? "bg-accent-soft/60 text-accent"
              : "text-text-muted hover:text-text-primary"
          }`}
        >
          {c}
        </button>
      ))}
    </div>
  );
}
