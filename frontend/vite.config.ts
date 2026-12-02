import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    host: '127.0.0.1',
    // Bind mounts do Docker no Windows/macOS não propagam eventos de arquivo.
    watch: { usePolling: process.env.VITE_USE_POLLING === 'true' },
  },
})
