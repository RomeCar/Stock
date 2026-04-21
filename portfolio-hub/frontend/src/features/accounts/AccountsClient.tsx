"use client";
import { useEffect, useState } from "react";
import { Shell } from "@/components/layout/Shell";
import { StatusBadge } from "@/components/cards/StatusBadge";
import { api, withCurrency } from "@/lib/api";
import { useCurrency } from "@/lib/currency";
import { fmtDateTime, fmtMoney } from "@/lib/format";
import type { AccountsResponse } from "@/lib/types";

export default function AccountsClient() {
  const currency = useCurrency((s) => s.currency);
  const [data, setData] = useState<AccountsResponse | null>(null);
  useEffect(() => {
    api.get<AccountsResponse>(withCurrency("/api/v1/portfolio/accounts", currency)).then(setData).catch(() => setData(null));
  }, [currency]);

  return (
    <Shell>
      <h1 className="text-xl font-semibold mb-4">Accounts</h1>
      <div className="card overflow-auto">
        <table className="dense">
          <thead>
            <tr>
              <th>Broker</th>
              <th>Account</th>
              <th>Name</th>
              <th>Type</th>
              <th>Base CCY</th>
              <th>Status</th>
              <th className="text-right">NAV (native)</th>
              <th className="text-right">NAV ({currency})</th>
              <th className="text-right">Cash ({currency})</th>
              <th className="text-right">Margin used</th>
              <th className="text-right">Open pos.</th>
              <th>Last sync</th>
            </tr>
          </thead>
          <tbody>
            {(data?.rows ?? []).map((r) => (
              <tr key={`${r.broker}-${r.account_id}`}>
                <td>{r.broker}</td>
                <td className="font-medium">{r.account_id}</td>
                <td>{r.name ?? "—"}</td>
                <td className="text-text-muted">{r.account_type ?? "—"}</td>
                <td className="text-text-muted">{r.base_currency}</td>
                <td><StatusBadge status={r.connection_status} /></td>
                <td className="text-right num">{fmtMoney(r.nav.native_amount, r.nav.native_currency)}</td>
                <td className="text-right num">{fmtMoney(r.nav.display_amount, currency)}</td>
                <td className="text-right num">{fmtMoney(r.cash.display_amount, currency)}</td>
                <td className="text-right num">{fmtMoney(r.margin_used.display_amount, currency)}</td>
                <td className="text-right num">{r.open_positions_count}</td>
                <td className="text-text-muted">{fmtDateTime(r.last_sync_at)}</td>
              </tr>
            ))}
            {(data?.rows ?? []).length === 0 ? (
              <tr>
                <td colSpan={12} className="text-center py-8 text-text-muted">No accounts yet. Connect a broker or enable mock mode.</td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </Shell>
  );
}
