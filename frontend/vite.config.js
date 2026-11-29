import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// In development Vite serves the SPA on :5173 and proxies the API to Django on :8000
// (set API_PORT to use another port). In production Django (WhiteNoise) serves dist/.
const api = `http://127.0.0.1:${process.env.API_PORT || 8000}`

export default defineConfig({
  plugins: [vue()],
  build: {
    // manifest.json lets Django find the hashed file name of site-pages.css,
    // the stylesheet its public pages share with the app.
    manifest: true,
    rollupOptions: {
      input: { main: 'index.html', 'site-pages': 'src/styles/site-pages.css' },
    },
  },
  server: {
    port: 5173,
    proxy: {
      '/api': api,
      '/admin': api,
      '/static': api,
      // public pages rendered by Django (search engines read these)
      '/free-math-worksheets': api,
      '/sitemap.xml': api,
      '/robots.txt': api,
    },
  },
  test: {
    environment: 'node',
  },
})
