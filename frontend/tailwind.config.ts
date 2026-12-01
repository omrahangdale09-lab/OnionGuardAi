import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{js,ts,jsx,tsx}", "./components/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: {
          950: "#071910",
          900: "#0c2418",
          800: "#123326",
          700: "#1c4a36",
          600: "#2d6a4f",
          500: "#40916c",
        },
        harvest: "#e07a3d",
        cream: "#f6f3ec",
      },
      fontFamily: {
        sans: ["var(--font-plus-jakarta)", "system-ui", "sans-serif"],
      },
      boxShadow: {
        card: "0 10px 30px rgba(18, 51, 38, 0.08)",
      },
    },
  },
  plugins: [],
};

export default config;
