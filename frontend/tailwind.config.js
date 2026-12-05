/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', '"Segoe UI"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      colors: {
        ink: { 950: '#0B1020', 900: '#0F1530', 800: '#161D3F', 700: '#222B55', 600: '#2F3A6B' },
        brand: { 50: '#F1EEFF', 100: '#E4DEFF', 200: '#CBBFFF', 400: '#8B74FF', 500: '#6D4FF5', 600: '#5B3DE0', 700: '#4A2FBF', 900: '#2A1A73' },
        page: '#F5F6FA',
      },
      boxShadow: {
        card: '0 1px 2px rgba(16,24,40,.05), 0 1px 3px rgba(16,24,40,.04)',
        pop: '0 12px 32px -8px rgba(16,24,40,.18)',
      },
    },
  },
  plugins: [],
}
