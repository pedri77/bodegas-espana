// Centro geográfico de cada municipio, a partir de la geometría del IGN (es-atlas). Uso: node scripts/centros-municipios.mjs <salida.json>
// Salida: { "<municipio normalizado>|<código de provincia>": [lon, lat] }, más { "provincias": { "<nombre normalizado>": "<código>" } }
import { writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { feature } from 'topojson-client';
import { geoCentroid } from 'd3-geo';
const require = createRequire(import.meta.url);
const es = require('es-atlas/es/municipalities.json');
const norm = (t) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9ñ]+/g, ' ').trim();
// «Font de la Figuera, la» → «la Font de la Figuera»; los nombres bilingües «A/B» valen por los dos
const formas = (nombre) => nombre.split('/').flatMap((n) => { const m = n.trim().match(/^(.*), (.+)$/); return [m ? `${m[2]} ${m[1]}` : n.trim(), m ? m[1] : null].filter(Boolean); });
const centros = {};
for (const f of feature(es, es.objects.municipalities).features) {
  const c = geoCentroid(f).map((x) => Math.round(x * 1e5) / 1e5);
  for (const n of formas(f.properties.name)) centros[`${norm(n)}|${String(f.id).slice(0, 2)}`] ??= c;
}
const provincias = {};
for (const g of es.objects.provinces.geometries) for (const n of formas(g.properties.name)) provincias[norm(n)] = String(g.id).padStart(2, '0');
writeFileSync(process.argv[2], JSON.stringify({ centros, provincias }));
console.log(Object.keys(centros).length, 'formas de municipio;', Object.keys(provincias).length, 'de provincia');
