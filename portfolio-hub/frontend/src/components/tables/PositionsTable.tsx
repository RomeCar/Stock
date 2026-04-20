"use client";
import { useMemo, useState } from "react";
import {
  ColumnDef,
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  SortingState,
  useReactTable,
} from "@tanstack/react-table";
import type { PositionRow } from "@/lib/types";
import { fmtMoney, fmtNumber, fmtPct, signClass } from "@/lib/format";

export type ValueMode = "native" | "display" | "both";

function MoneyCell({
  row,
  mode,
  source,
  ccy,
  isPnl,
}: {
  row: PositionRow;
  mode: ValueMode;
  source: "market_value" | "unrealized_pnl";
  ccy: string;
  isPnl?: boolean;
}) {
  const m = source === "market_value" ? row.market_value : row.unrealized_pnl;
  const sig = isPnl ? signClass(m.display_amount) : "";
  if (mode === "native")
    return <span className={`num ${sig}`}>{fmtMoney(m.native_amount, m.native_currency, { signed: isPnl })}</span>;
  if (mode === "display")
    return <span className={`num ${sig}`}>{fmtMoney(m.display_amount, ccy, { signed: isPnl })}</span>;
  return (
    <span className={`num ${sig}`}>
      <div>{fmtMoney(m.display_amount, ccy, { signed: isPnl })}</div>
      <div className="text-[11px] text-text-muted">{fmtMoney(m.native_amount, m.native_currency, { signed: isPnl })}</div>
    </span>
  );
}

export function PositionsTable({
  rows,
  ccy,
  mode,
  onSelect,
}: {
  rows: PositionRow[];
  ccy: string;
  mode: ValueMode;
  onSelect?: (row: PositionRow) => void;
}) {
  const [sorting, setSorting] = useState<SortingState>([
    { id: "market_value", desc: true },
  ]);

  const columns = useMemo<ColumnDef<PositionRow>[]>(
    () => [
      { header: "Broker", accessorKey: "broker", cell: (c) => <span className="text-text-muted">{c.getValue<string>()}</span> },
      { header: "Account", accessorKey: "account_id", cell: (c) => <span className="text-text-muted">{c.getValue<string>()}</span> },
      { header: "Symbol", accessorKey: "symbol", cell: (c) => <span className="font-medium">{c.getValue<string>() ?? "—"}</span> },
      { header: "Instrument", accessorKey: "instrument_name" },
      { header: "Asset", accessorKey: "asset_class", cell: (c) => <span className="text-text-muted">{c.getValue<string>() ?? "—"}</span> },
      {
        header: "Side",
        accessorKey: "side",
        cell: (c) => {
          const v = c.getValue<string>();
          return <span className={v === "LONG" ? "pos" : "neg"}>{v}</span>;
        },
      },
      { header: "Qty", accessorKey: "quantity", cell: (c) => <span className="num">{fmtNumber(c.getValue<number>(), 2)}</span> },
      { header: "Avg Price", accessorKey: "avg_open_price", cell: (c) => <span className="num">{fmtNumber(c.getValue<number>(), 4)}</span> },
      { header: "Last", accessorKey: "market_price", cell: (c) => <span className="num">{fmtNumber(c.getValue<number>(), 4)}</span> },
      { header: "CCY", accessorKey: "instrument_currency", cell: (c) => <span className="text-text-muted">{c.getValue<string>()}</span> },
      {
        id: "market_value",
        header: "Market Value",
        accessorFn: (r) => Number(r.market_value.display_amount ?? 0),
        cell: (c) => <MoneyCell row={c.row.original} mode={mode} source="market_value" ccy={ccy} />,
      },
      {
        id: "unrealized_pnl",
        header: "Unrealized P/L",
        accessorFn: (r) => Number(r.unrealized_pnl.display_amount ?? 0),
        cell: (c) => <MoneyCell row={c.row.original} mode={mode} source="unrealized_pnl" ccy={ccy} isPnl />,
      },
      {
        header: "Weight",
        accessorKey: "weight",
        cell: (c) => <span className="num text-text-muted">{fmtPct(c.getValue<number>())}</span>,
      },
    ],
    [ccy, mode]
  );

  const table = useReactTable({
    data: rows,
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  return (
    <div className="card overflow-hidden">
      <div className="max-h-[70vh] overflow-auto">
        <table className="dense">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id}>
                {hg.headers.map((h) => {
                  const canSort = h.column.getCanSort();
                  const sort = h.column.getIsSorted();
                  return (
                    <th
                      key={h.id}
                      onClick={canSort ? h.column.getToggleSortingHandler() : undefined}
                      className={canSort ? "cursor-pointer select-none" : ""}
                    >
                      {flexRender(h.column.columnDef.header, h.getContext())}
                      {sort === "asc" ? " ▲" : sort === "desc" ? " ▼" : ""}
                    </th>
                  );
                })}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((r) => (
              <tr
                key={r.id}
                className="cursor-pointer"
                onClick={() => onSelect?.(r.original)}
              >
                {r.getVisibleCells().map((cell) => (
                  <td key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>
                ))}
              </tr>
            ))}
            {rows.length === 0 ? (
              <tr>
                <td colSpan={columns.length} className="text-center py-8 text-text-muted">
                  No positions match the current filters.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
    </div>
  );
}
