import { defineConfig } from 'vite'

export default defineConfig({
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8767',
        changeOrigin: true,
        configure(proxy) {
          proxy.on('proxyReq', (outgoing, incoming) => {
            const origin = incoming.headers.origin
            if (origin === 'http://127.0.0.1:5173' || origin === 'http://localhost:5173') {
              outgoing.setHeader('origin', 'http://127.0.0.1:8767')
            }
          })
        },
      },
    },
  },
})
