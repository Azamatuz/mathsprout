import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// In development Vite serves the SPA on :5173 and proxies the API to Django on :8000.
// In production Django (WhiteNoise) serves the built files from dist/.
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/admin': 'http://127.0.0.1:8000',
      '/static': 'http://127.0.0.1:8000',
      // public pages rendered by Django (search engines read these)
      '/free-math-worksheets': 'http://127.0.0.1:8000',
      '/sitemap.xml': 'http://127.0.0.1:8000',
      '/robots.txt': 'http://127.0.0.1:8000',
    },
  },
  test: {
    environment: 'node',
  },
})
