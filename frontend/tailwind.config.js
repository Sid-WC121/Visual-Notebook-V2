/** Tailwind config — dark indigo theme. */
/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0e0e12",
        panel: "#16161a",
        panel2: "#1c1c22",
        panel3: "#232329",
        border: "#2a2a30",
        border2: "#3a3a44",
        text: "#e8e8ee",
        textd: "#c8c8d0",
        textdim: "#9a9aa8",
        textmute: "#6a6a78",
        accent: "#6366f1",
        accentl: "#818cf8",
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
        card: "0 4px 20px rgba(0,0,0,0.3)",
        pop: "0 16px 48px rgba(0,0,0,0.7), 0 0 0 1px rgba(99,102,241,0.15)",
        glow: "0 0 0 3px rgba(99,102,241,0.22)",
      },
    },
  },
  plugins: [],
};
