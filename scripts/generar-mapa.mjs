// Genera src/lib/mapa.generado.json: el mapa de comunidades autónomas ya proyectado.
// Se ejecuta a mano (npm run mapa) si cambia la geometría o las coordenadas de las bodegas; el resultado se guarda en el repositorio.
// Geometría: es-atlas (Instituto Geográfico Nacional). Proyección: cónica conforme con Canarias en recuadro.
import { readFileSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { feature, mesh } from 'topojson-client';
import { geoPath } from 'd3-geo';

const require = createRequire(import.meta.url);
const raiz = join(dirname(fileURLToPath(import.meta.url)), '..');

// d3-composite-projections publica un UMD dentro de un paquete "type: module" que Node no sabe importar:
// se evalúa a mano el fichero UMD dándole sus dos dependencias.
const umd = readFileSync(join(raiz, 'node_modules/d3-composite-projections/d3-composite-projections.js'), 'utf8');
const compuestas = {};
const d3geo = await import('d3-geo');
const d3path = await import('d3-path');
new Function('exports', 'require', 'module', 'define', umd)(compuestas, (id) => (id === 'd3-geo' ? d3geo : d3path), { exports: compuestas }, undefined);

const es = require('es-atlas/es/autonomous_regions.json');
const NOMBRES = { 'Cataluña/Catalunya': 'Cataluña', 'Comunidad Foral de Navarra': 'Navarra', 'País Vasco/Euskadi': 'País Vasco' };
const SIN_DATOS = new Set(['18', '19', '20']); // Ceuta, Melilla y Gibraltar

const proyeccion = compuestas.geoConicConformalSpain();
const trazar = geoPath(proyeccion);
const regiones = feature(es, es.objects.autonomous_regions).features;
const r = (n) => Math.round(n * 10) / 10;
const redondear = (d) => (d ?? '').replace(/-?\d+\.\d+/g, (n) => String(r(Number(n))));
const [[x0, y0], [x1, y1]] = trazar.bounds({ type: 'FeatureCollection', features: regiones });
const marco = 8;

const salida = {
  viewBox: [r(x0 - marco), r(y0 - marco), r(x1 - x0 + marco * 2), r(y1 - y0 + marco * 2)].join(' '),
  comunidades: regiones.map((f) => {
    const [cx, cy] = trazar.centroid(f);
    return { id: f.id, nombre: NOMBRES[f.properties.name] ?? f.properties.name, d: redondear(trazar(f)), cx: r(cx), cy: r(cy), interactiva: !SIN_DATOS.has(f.id) };
  }),
  fronteras: redondear(trazar(mesh(es, es.objects.autonomous_regions, (a, b) => a !== b))),
  recuadroCanarias: redondear(proyeccion.getCompositionBorders()),
};
writeFileSync(join(raiz, 'src/lib/mapa.generado.json'), JSON.stringify(salida) + '\n');
// El mismo mapa como fichero estático: las fichas lo citan con <use> en vez de repetir 90 KB de trazados en cada página.
writeFileSync(join(raiz, 'public/mapa.svg'), `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${salida.viewBox}"><defs>${salida.comunidades.map((c) => `<path id="c${c.id}" d="${c.d}"/>`).join('')}<path id="lindes" d="${salida.fronteras}"/><path id="canarias" d="${salida.recuadroCanarias}"/></defs></svg>\n`);

// Bodegas con coordenadas, proyectadas con la misma proyección: src/lib/puntos.generado.json → { id: [x, y] }
import { readdirSync } from 'node:fs';
const puntos = {};
for (const f of readdirSync(join(raiz, 'data/bodegas')).filter((n) => n.endsWith('.json'))) {
  for (const b of JSON.parse(readFileSync(join(raiz, 'data/bodegas', f), 'utf8'))) {
    const p = Array.isArray(b.coordenadas) ? proyeccion(b.coordenadas) : null;
    if (p) puntos[b.id] = [r(p[0]), r(p[1])];
  }
}
// Centro de cada zona, con la clave «zona:<id>»
for (const z of JSON.parse(readFileSync(join(raiz, 'data/zonas.json'), 'utf8'))) {
  const p = Array.isArray(z.centro) ? proyeccion(z.centro) : null;
  if (p) puntos[`zona:${z.id}`] = [r(p[0]), r(p[1])];
}
writeFileSync(join(raiz, 'src/lib/puntos.generado.json'), JSON.stringify(puntos) + '\n');
console.log(`Puntos generados: ${Object.keys(puntos).length} (bodegas con coordenadas y centros de zona)`);
console.log(`Mapa generado: ${salida.comunidades.length} territorios, viewBox ${salida.viewBox}`);
