import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx,js,jsx,mdx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        bg: {
          base: "#0b0d12",
          raised: "#11141b",
          subtle: "#151924",
        },
        border: {
          subtle: "#1e2433",
          DEFAULT: "#262d40",
        },
        text: {
          primary: "#e6e9f0",
          muted: "#8a93a8",
          faint: "#565e72",
        },
        accent: {
          DEFAULT: "#6aa7ff",
          soft: "#2b4a7a",
        },
        pos: "#4ade80",
        neg: "#f87171",
        warn: "#fbbf24",
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "sans-serif",
        ],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      fontVariantNumeric: {
        tabular: "tabular-nums",
      },
      borderRadius: {
        md: "6px",
        lg: "10px",
      },
    },
  },
  plugins: [],
};

export default config;
