"use client";
import { create } from "zustand";
import { persist } from "zustand/middleware";
import { api } from "./api";
import type { SettingsResponse } from "./types";

export const SUPPORTED = (
  process.env.NEXT_PUBLIC_SUPPORTED_DISPLAY_CURRENCIES ?? "EUR,USD,AUD,DKK"
)
  .split(",")
  .map((s) => s.trim().toUpperCase())
  .filter(Boolean);

type State = {
  currency: string;
  hydrated: boolean;
  setCurrency: (c: string) => void;
  loadFromServer: () => Promise<void>;
};

export const useCurrency = create<State>()(
  persist(
    (set, get) => ({
      currency: SUPPORTED[0] ?? "EUR",
      hydrated: false,
      setCurrency: (c: string) => {
        const next = c.toUpperCase();
        if (!SUPPORTED.includes(next)) return;
        set({ currency: next });
        // Best-effort persistence; ignore errors.
        api
          .patch<SettingsResponse>("/api/v1/settings", { preferred_display_currency: next })
          .catch(() => undefined);
      },
      loadFromServer: async () => {
        try {
          const s = await api.get<SettingsResponse>("/api/v1/settings");
          set({ currency: s.preferred_display_currency, hydrated: true });
        } catch {
          set({ hydrated: true });
        }
      },
    }),
    { name: "portfolio-hub:currency" }
  )
);
