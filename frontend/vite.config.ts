import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Port 5174 so it does not clash with tasks-ui (5173); ticket-api allows this origin in CORS.
  server: { port: 5174, strictPort: true },
})
