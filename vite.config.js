import { defineConfig } from 'vite';
import { svelte } from '@sveltejs/vite-plugin-svelte';

export default defineConfig({
  plugins: [svelte()],
  server: {
    hmr: {
      overlay: false
    },
    strictPort: false,
    port: 5173
  }
}); 