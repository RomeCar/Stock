"use client";
import { useEffect, useState } from "react";
import { Shell } from "@/components/layout/Shell";
import { ChartCard } from "@/components/cards/ChartCard";
import { KpiCard } from "@/components/cards/KpiCard";
import { AllocationPie } from "@/components/charts/AllocationPie";
import { CurrencyExposureBar } from "@/components/charts/CurrencyExposureBar";
import { api, withCurrency } from "@/lib/api";
import { useCurrency } from "@/lib/currency";
import { fmtMoney } from "@/lib/format";
import type { ExposureResponse } from "@/lib/types";

export default function ExposureClient() {
  const currency = useCurrency((s) => s.currency);
  const [data, setData] = useState<ExposureResponse | null>(null);
  useEffect(() => {
    api.get<ExposureResponse>(withCurrency("/api/v1/portfolio/exposure", currency)).then(setData).catch(() => setData(null));
  }, [currency]);

  return (
    <Shell>
      <h1 className="text-xl font-semibold mb-4">Exposure</h1>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-5">
        <KpiCard label="Gross" value={fmtMoney(data?.gross_exposure, currency)} />
        <KpiCard label="Net" value={fmtMoney(data?.net_exposure, currency)} />
        <KpiCard label="Long" value={fmtMoney(data?.long_exposure, currency)} tone="pos" />
        <KpiCard label="Short" value={fmtMoney(data?.short_exposure, currency)} tone="neg" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <ChartCard title="Currency exposure (gross)">
          <CurrencyExposureBar slices={data?.by_currency_gross ?? []} ccy={currency} />
        </ChartCard>
        <ChartCard title="By broker">
          <AllocationPie slices={data?.by_broker_gross ?? []} ccy={currency} />
        </ChartCard>
        <ChartCard title="By asset class">
          <AllocationPie slices={data?.by_asset_class_gross ?? []} ccy={currency} />
        </ChartCard>
      </div>
    </Shell>
  );
}
