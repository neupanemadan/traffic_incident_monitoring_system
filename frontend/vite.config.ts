import { fileURLToPath, URL } from 'node:url'
import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const apiUrl = env.VITE_API_URL || 'http://localhost:8000'

  return {
    plugins: [
      vue(),
      vueDevTools(),
    ],
    resolve: {
      alias: {
        '@': fileURLToPath(new URL('./src', import.meta.url)),
      },
    },
    server: {
      port: 5173,
      proxy: {
        // REST API
        '/api': {
          target: apiUrl,
          changeOrigin: true,
        },
        // WebSocket — must use ws: protocol
        '/ws': {
          target: apiUrl.replace('http', 'ws'),
          ws: true,
          changeOrigin: true,
        },
      },
    },
  }
})
