import { defineConfig } from 'astro/config';

export default defineConfig({
  base: './',
  output: 'static',
  vite: {
    build: {
      rollupOptions: {
        external: ['three', /^three\/addons\//],
      },
    },
  },
});
