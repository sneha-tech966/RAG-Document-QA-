import type { Config } from "tailwindcss";

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"IBM Plex Sans"', "system-ui", "sans-serif"],
        serif: ['"Source Serif 4"', "Georgia", "serif"],
      },
      colors: {
        desk: {
          bg: "#F5F7FA",
          text: "#16213A",
          primary: "#2F54EB",
          evidence: "#FFE45C",
          pass: "#18794E",
          refuse: "#C2362B",
        },
        hero: {
          from: "#1B1250",
          to: "#2E1A78",
          violet: "#7B5CFF",
          pink: "#E56BB5",
          orange: "#FFA62B",
        },
      },
    },
  },
  plugins: [],
} satisfies Config;
