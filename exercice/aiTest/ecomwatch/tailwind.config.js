export default {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}'
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        primary: '#1A1A1A',    // Rich Black
        secondary: '#C9B037',   // Gold
        accent: '#D4AF37',      // Metallic Gold
        background: '#FFFFFF',
        text: '#333333',
        error: '#D32F2F',
        success: '#2E7D32'
      },
      fontFamily: {
        heading: ['Playfair Display', 'serif'],
        body: ['Raleway', 'sans-serif'],
        numbers: ['Montserrat', 'sans-serif']
      }
    }
  }
}