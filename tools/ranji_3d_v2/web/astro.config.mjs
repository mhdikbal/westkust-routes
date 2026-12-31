import { defineConfig } from 'astro/config';

export default defineConfig({
  base: '/atlas/riset/ranji-3d',
  trailingSlash: 'always',
  output: 'static',
  build: {
    format: 'directory',
  },
  vite: {
    build: {
      rollupOptions: {
        external: ['three', /^three\/addons\//],
      },
    },
  },
});
