/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./templates/**/*.{html,js}",
    "./accounts/**/*.py",  // Include Django view files that might generate dynamic classes
    "./billing/**/*.py",
    "./websites/**/*.py",
    "./background_jobs/**/*.py"
  ],
  theme: {
    extend: {
      colors: {
        primary: '#5DDED6',
        secondary: '#8b5cf6',
        dark: '#1e293b',
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      },
      animation: {
        'float': 'float 3s ease-in-out infinite',
      },
      keyframes: {
        float: {
          '0%, 100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-10px)' },
        }
      }
    },
  },
  plugins: [],
}
