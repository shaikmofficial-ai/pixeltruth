/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      colors: {
        forensic: {
          bg: "#0a0e17",
          panel: "#0f172a",
          panel2: "#111a2e",
          border: "#1e293b",
          cyan: "#22d3ee",
          cyanDim: "#0e7490",
          blue: "#3b82f6",
          red: "#f43f5e",
          green: "#34d399",
          amber: "#fbbf24",
          text: "#e2e8f0",
          muted: "#94a3b8",
        },
      },
      boxShadow: {
        glow: "0 0 20px rgba(34, 211, 238, 0.35)",
        glowRed: "0 0 20px rgba(244, 63, 94, 0.35)",
        glowGreen: "0 0 20px rgba(52, 211, 153, 0.35)",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: 0, transform: "translateY(6px)" },
          "100%": { opacity: 1, transform: "translateY(0)" },
        },
        scanline: {
          "0%": { backgroundPosition: "0 0" },
          "100%": { backgroundPosition: "0 100%" },
        },
        pulseGlow: {
          "0%, 100%": { opacity: 0.6 },
          "50%": { opacity: 1 },
        },
        shimmer: {
          "0%": { backgroundPosition: "-500px 0" },
          "100%": { backgroundPosition: "500px 0" },
        },
      },
      animation: {
        fadeIn: "fadeIn 0.4s ease-out both",
        scanline: "scanline 8s linear infinite",
        pulseGlow: "pulseGlow 2s ease-in-out infinite",
        shimmer: "shimmer 1.6s linear infinite",
      },
    },
  },
  plugins: [],
};
