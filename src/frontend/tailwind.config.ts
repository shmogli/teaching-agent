import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        border: "hsl(var(--border))",
        text: "hsl(var(--text))",
        muted: "hsl(var(--muted))",
        bg: "hsl(var(--bg))",
        panel: "hsl(var(--panel))",
        accent: "hsl(var(--accent))",
        accent2: "hsl(var(--accent2))",
        warn: "hsl(var(--warn))"
      },
      boxShadow: {
        soft: "0 1px 2px rgba(0,0,0,0.04), 0 8px 24px rgba(0,0,0,0.06)"
      }
    }
  },
  plugins: []
} satisfies Config;

