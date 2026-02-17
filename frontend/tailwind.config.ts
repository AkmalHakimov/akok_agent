import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}"
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#0B1220",
        panel: "#111A2C",
        ink: "#E6EDF9",
        muted: "#8AA0BE",
        accent: "#22D3EE",
        accentSoft: "#164E63"
      },
      boxShadow: {
        pulse: "0 0 0 1px rgba(34, 211, 238, 0.2), 0 15px 40px rgba(8, 145, 178, 0.2)"
      }
    }
  },
  plugins: []
};

export default config;
