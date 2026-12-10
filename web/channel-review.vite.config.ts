import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { fileURLToPath } from 'node:url';

export default defineConfig({
  plugins: [react()],
  base: './',
  build: {
    outDir: 'dist/channel-review',
    emptyOutDir: false,
    assetsDir: 'assets',
    rolldownOptions: {
      input: ['analysis.html', 'trajectories.html'].map(page => fileURLToPath(new URL(page, import.meta.url))),
    },
  },
});
