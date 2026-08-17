/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          bg: '#080B11',       // Deep space background
          surface: '#0F1524',  // Slate card surfaces
          border: '#1E293B',   // Slate borders
          active: '#2E3F5F',   // Active states
          primary: '#3B82F6',  // Indigo blue
          success: '#10B981',  // Bullish green
          danger: '#EF4444',   // Bearish red
          warning: '#F59E0B',  // Volatility amber
          text: '#F1F5F9',     // Primary text
          muted: '#94A3B8'     // Muted text
        }
      },
      fontFamily: {
        sans: ['Outfit', 'Inter', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
