import { defineConfig } from 'astro/config';

export default defineConfig({
  base: '/atlas/riset/penyakit',
  output: 'static',
  build: {
    format: 'directory',
  },
});
