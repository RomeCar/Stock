const CCY_LOCALE: Record<string, string> = {
  EUR: "en-IE",
  USD: "en-US",
  AUD: "en-AU",
  DKK: "da-DK",
};

export function fmtMoney(value: string | number | null | undefined, ccy: string, opts: { compact?: boolean; signed?: boolean } = {}) {
  if (value === null || value === undefined) return "—";
  const num = typeof value === "string" ? Number(value) : value;
  if (!Number.isFinite(num)) return "—";
  const locale = CCY_LOCALE[ccy] ?? "en-US";
  const formatter = new Intl.NumberFormat(locale, {
    style: "currency",
    currency: ccy,
    notation: opts.compact ? "compact" : "standard",
    maximumFractionDigits: opts.compact ? 2 : 2,
    signDisplay: opts.signed ? "exceptZero" : "auto",
  });
  return formatter.format(num);
}

export function fmtNumber(value: string | number | null | undefined, digits = 2) {
  if (value === null || value === undefined) return "—";
  const num = typeof value === "string" ? Number(value) : value;
  if (!Number.isFinite(num)) return "—";
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits,
  }).format(num);
}

export function fmtPct(weight: number | null | undefined) {
  if (weight === null || weight === undefined || !Number.isFinite(weight)) return "—";
  return `${(weight * 100).toFixed(1)}%`;
}

export function fmtDateTime(s: string | null | undefined) {
  if (!s) return "—";
  try {
    const d = new Date(s);
    return d.toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" });
  } catch {
    return s;
  }
}

export function signClass(v: string | number | null | undefined) {
  if (v === null || v === undefined) return "";
  const n = typeof v === "string" ? Number(v) : v;
  if (!Number.isFinite(n) || n === 0) return "";
  return n > 0 ? "pos" : "neg";
}
