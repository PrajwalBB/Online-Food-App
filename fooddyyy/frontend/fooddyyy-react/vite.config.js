import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { VitePWA } from 'vite-plugin-pwa'

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      manifest: {
        name: 'Fooddyyy',
        short_name: 'Fooddyyy',
        description: 'Food delivery app',
        theme_color: '#ffffff',
        icons: [
          { src: '/favicon.svg', sizes: 'any', type: 'image/svg+xml' },
          { src: '/icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: '/icon-512.png', sizes: '512x512', type: 'image/png' }
        ]
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,svg,png,ico,woff2}']
      }
    })
  ],
  server: {
    host: '0.0.0.0',
    proxy: {
      '/restaurants': 'http://localhost:8000',
      '/menu': 'http://localhost:8000',
      '/cart': 'http://localhost:8000',
      '/orders': 'http://localhost:8000',
      '/promos': 'http://localhost:8000',
      '/promo': 'http://localhost:8000',
      '/profile': 'http://localhost:8000',
      '/categories': 'http://localhost:8000',
      '/combos': 'http://localhost:8000',
      '/bulk-discounts': 'http://localhost:8000',
      '/spend-save': 'http://localhost:8000',
      '/geocode': {
        target: 'https://nominatim.openstreetmap.org',
        changeOrigin: true,
        headers: { 'User-Agent': 'Fooddyyy/1.0' },
        rewrite: path => path.replace(/^\/geocode/, '')
      }
    }
  }
})
