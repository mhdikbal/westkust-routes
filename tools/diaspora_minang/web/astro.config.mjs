import { defineConfig } from 'astro/config';

export default defineConfig({
  output: 'static',
  base: '/atlas/riset/diaspora',
  trailingSlash: 'always',
  build: {
    format: 'directory',
  },
});
