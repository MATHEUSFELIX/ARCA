import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}"
  ],
  theme: {
    extend: {
      colors: {
        mcRed: "#EB001B",
        mcOrange: "#F79E1B",
        mcOverlap: "#FF5F00",
        mcDark: "#1A1A2A"
      }
    }
  },
  plugins: []
};

export default config;
