/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        obsidian: "#070B14",
        panel: "#0D1322",
        surface: "#121A2E",
        borderline: "#1E2942",
      },
    },
  },
  plugins: [],
};
