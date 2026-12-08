import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        parchment: "#FAF8F4",
        sand: "#F3EFE6",
        terracotta: "#7C2D12",
        saffron: "#B45309",
        ink: "#1C1917",
      },
    },
  },
  plugins: [],
};

export default config;
