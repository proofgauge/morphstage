import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';

const repoRoot = path.resolve(__dirname, '../..');

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@schema': path.join(repoRoot, 'schema'),
      '@presets': path.join(repoRoot, 'presets'),
    },
  },
  server: {
    fs: {
      allow: [repoRoot],
    },
    port: 5173,
  },
  build: {
    sourcemap: true,
    target: 'es2022',
  },
});
