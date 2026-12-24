import { defineConfig } from 'vite'

export default defineConfig({
  // Only the real pages: chromebook/ holds the whole game as one big page, which must not be searched through.
  optimizeDeps: { entries: ['index.html', 'rmodel.html'] },
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
    // Other devices on the network may play, but must never download accounts, passwords or the server's code.
    fs: { deny: ['.env', '.env.*', '*.{crt,pem}', '**/data/*.sqlite*', '**/server/**', '**/.claude/**'] },
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true,
      },
      '/ws': {
        target: 'ws://127.0.0.1:8080',
        ws: true,
      },
    },
  },
  // `npm run friends`: the finished game for guests from outside. Only this PC can reach it, until its owner forwards the port.
  preview: {
    host: '127.0.0.1',
    port: 4173,
    strictPort: true,
    allowedHosts: ['.devtunnels.ms', '.app.github.dev'],
  },
  build: {
    // Three.js and its post-processing shaders fit within the agreed 1 MiB budget.
    chunkSizeWarningLimit: 1024,
    rollupOptions: {
      // The game, and RModel, the viewer of its files.
      input: { index: 'index.html', rmodel: 'rmodel.html' },
      output: {
        manualChunks(id) {
          if (id.includes('/node_modules/three/')) return 'three-vendor'
          if (id.includes('/node_modules/peerjs/')) return 'peer-vendor'
        },
      },
    },
  },
})
