/** Tailwind config — light minimalist theme (white surfaces, slate text,
 * single indigo accent). Most type-coloured pills use Tailwind's built-in
 * `*-50 / *-700 / *-200` triplets, so changes here propagate everywhere. */
/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#fafafa",
        panel: "#ffffff",
        panel2: "#f9fafb",
        panel3: "#f3f4f6",
        border: "#e5e7eb",
        border2: "#d1d5db",
        text: "#0f172a",
        textd: "#334155",
        textdim: "#64748b",
        textmute: "#94a3b8",
        accent: "#4f46e5",
        accentl: "#6366f1",
        accent50: "#eef2ff",
        success: "#10b981",
        warn: "#f59e0b",
        danger: "#ef4444",
        pink: "#ec4899",
      },
      fontFamily: {
        sans: ["-apple-system", "system-ui", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["ui-monospace", "SF Mono", "Menlo", "monospace"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(0,0,0,0.04)",
        pop: "0 8px 24px rgba(15,23,42,0.10), 0 1px 2px rgba(15,23,42,0.06)",
        glow: "0 0 0 3px rgba(79,70,229,0.18)",
      },
      keyframes: {
        "progress-ind": {
          "0%": { transform: "translateX(-100%)" },
          "100%": { transform: "translateX(100%)" },
        },
      },
      animation: {
        "progress-ind": "progress-ind 1.5s infinite linear",
      },
    },
  },
  plugins: [],
};
