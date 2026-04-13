/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./context/**/*.{js,ts,jsx,tsx,mdx}",
    "./lib/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Duolingo-inspired primary blue
        primary: {
          DEFAULT: '#0066FF',
          hover: '#0052CC',
          light: '#E3F2FF',
          dark: '#0047B3',
        },
        // Apple-style blues (mapped to Duolingo blue)
        'apple-blue': {
          50: '#E3F2FF',
          100: '#E3F2FF',
          200: '#B3D9FF',
          300: '#80BFFF',
          400: '#0066FF',
          500: '#0066FF',
          600: '#0052CC',
          700: '#0047B3',
          800: '#003D99',
          900: '#003380',
        },
        // Apple-style grays
        'apple-gray': {
          50: '#FAFAFA',
          100: '#F7F7F7',
          200: '#E5E5E5',
          300: '#CCCCCC',
          400: '#999999',
          500: '#777777',
          600: '#5C5C5C',
          700: '#3C3C3C',
          800: '#2B2B2B',
          900: '#1A1A1A',
        },
        // Semantic colors
        success: '#00C853',
        warning: '#FFC107',
        error: '#FF4444',
      },
      borderRadius: {
        sm: '8px',
        DEFAULT: '16px',
        lg: '24px',
        xl: '32px',
        '2xl': '32px',
        '3xl': '32px',
        full: '9999px',
      },
      boxShadow: {
        'apple-sm': '0 2px 8px rgba(0, 102, 255, 0.08)',
        'apple': '0 4px 12px rgba(0, 102, 255, 0.12)',
        'apple-md': '0 8px 24px rgba(0, 102, 255, 0.15)',
        'apple-lg': '0 12px 32px rgba(0, 102, 255, 0.18)',
        'apple-xl': '0 20px 48px rgba(0, 102, 255, 0.20)',
      },
      transitionTimingFunction: {
        'apple-smooth': 'cubic-bezier(0.34, 1.56, 0.64, 1)',
        'apple-ease': 'cubic-bezier(0.16, 1, 0.3, 1)',
      },
    },
  },
  plugins: [],
}
