import { defineConfig } from 'astro/config';

// Si cambias el nombre del repositorio o usas dominio propio, ajusta `site` y `base`.
export default defineConfig({
  site: 'https://pedri77.github.io',
  base: '/bodegas-espana',
  trailingSlash: 'always',
});
