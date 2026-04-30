"use client";
import { create } from "zustand";
import { persist } from "zustand/middleware";
import { api } from "./api";
import type { SettingsResponse } from "./types";

// Single source of truth: the backend's `Settings.supported_display_currencies`.
// Exposed via `GET /api/v1/settings`. The store hydrates on first mount via
// `loadFromServer()` (called from the Topbar). There is intentionally NO
// build-time fallback list here — duplicating it across backend env and
// frontend env was the drift we removed in this refactor.

type State = {
  currency: string;
  supported: string[];
  hydrated: boolean;
  setCurrency: (c: string) => void;
  loadFromServer: () => Promise<void>;
};

export const useCurrency = create<State>()(
  persist(
    (set, get) => ({
      // `currency` defaults to EUR purely as a render-time placeholder until
      // `loadFromServer` resolves. It is overwritten by the server's
      // `preferred_display_currency`.
      currency: "EUR",
      supported: [],
      hydrated: false,
      setCurrency: (c: string) => {
        const next = c.toUpperCase();
        const { supported } = get();
        // Reject values not blessed by the backend. If the store hasn't
        // hydrated yet we silently no-op instead of guessing.
        if (supported.length === 0 || !supported.includes(next)) return;
        set({ currency: next });
        // Best-effort persistence; ignore errors.
        api
          .patch<SettingsResponse>("/api/v1/settings", { preferred_display_currency: next })
          .catch(() => undefined);
      },
      loadFromServer: async () => {
        try {
          const s = await api.get<SettingsResponse>("/api/v1/settings");
          set({
            currency: s.preferred_display_currency,
            supported: s.supported_display_currencies,
            hydrated: true,
          });
        } catch {
          set({ hydrated: true });
        }
      },
    }),
    {
      name: "portfolio-hub:currency",
      // Only persist the user's selection. The supported list is owned by the
      // server; persisting it would defeat the single-source-of-truth point.
      partialize: (s) => ({ currency: s.currency }),
    }
  )
);
