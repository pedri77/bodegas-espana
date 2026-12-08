// Valida todos los ficheros de data/ contra schema/bodegas.schema.v5.json
// y comprueba la integridad de referencias entre entidades.
import { readFileSync, readdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';

const raiz = join(dirname(fileURLToPath(import.meta.url)), '..');
const leer = (ruta) => JSON.parse(readFileSync(join(raiz, ruta), 'utf8'));
const leerCarpeta = (carpeta) =>
  readdirSync(join(raiz, carpeta))
    .filter((f) => f.endsWith('.json'))
    .sort()
    .flatMap((f) => leer(join(carpeta, f)));

const datos = {
  meta: leer('data/meta.json'),
  tiendas: leer('data/tiendas.json'),
  zonas: leer('data/zonas.json'),
  variedades: leer('data/variedades.json'),
  bodegas: leerCarpeta('data/bodegas'),
  vinos: leerCarpeta('data/vinos'),
};

const errores = [];

const ajv = new Ajv2020({ allErrors: true, strict: false });
addFormats(ajv);
const validar = ajv.compile(leer('schema/bodegas.schema.v5.json'));
if (!validar(datos)) {
  for (const e of validar.errors) errores.push(`esquema ${e.instancePath || '/'}: ${e.message}`);
}

const ids = (lista) => new Set(lista.map((x) => x.id));
const duplicados = (lista, nombre) => {
  const vistos = new Set();
  for (const x of lista) {
    if (vistos.has(x.id)) errores.push(`${nombre}: id duplicado "${x.id}"`);
    vistos.add(x.id);
  }
};
duplicados(datos.tiendas, 'tiendas');
duplicados(datos.zonas, 'zonas');
duplicados(datos.variedades, 'variedades');
duplicados(datos.bodegas, 'bodegas');
duplicados(datos.vinos, 'vinos');

const zonas = ids(datos.zonas);
const variedades = ids(datos.variedades);
const bodegas = ids(datos.bodegas);
const tiendas = ids(datos.tiendas);

for (const z of datos.zonas) {
  if (z.zona_padre && !zonas.has(z.zona_padre)) errores.push(`zona ${z.id}: zona_padre "${z.zona_padre}" no existe`);
  if (z.figura === 'subzona' && !z.zona_padre) errores.push(`zona ${z.id}: una subzona necesita zona_padre`);
  for (const v of z.variedades ?? []) {
    if (!variedades.has(v.variedad)) errores.push(`zona ${z.id}: variedad "${v.variedad}" no existe`);
  }
  if (z.verificado && (z.fuentes ?? []).length === 0) errores.push(`zona ${z.id}: verificado sin fuentes`);
}
for (const b of datos.bodegas) {
  for (const z of b.zonas ?? []) if (!zonas.has(z)) errores.push(`bodega ${b.id}: zona "${z}" no existe`);
  if (b.verificado && (b.fuentes ?? []).length === 0) errores.push(`bodega ${b.id}: verificado sin fuentes`);
}
for (const v of datos.vinos) {
  if (!bodegas.has(v.bodega)) errores.push(`vino ${v.id}: bodega "${v.bodega}" no existe`);
  if (v.zona && !zonas.has(v.zona)) errores.push(`vino ${v.id}: zona "${v.zona}" no existe`);
  if (v.figura === 'sin-ig' && v.zona) errores.push(`vino ${v.id}: figura sin-ig con zona asignada`);
  if (v.figura !== 'sin-ig' && !v.zona) errores.push(`vino ${v.id}: figura ${v.figura} sin zona`);
  for (const c of v.compra ?? []) {
    if (!tiendas.has(c.tienda)) errores.push(`vino ${v.id}: tienda "${c.tienda}" no existe`);
  }
  for (const x of v.variedades ?? []) {
    if (!variedades.has(x.variedad)) errores.push(`vino ${v.id}: variedad "${x.variedad}" no existe`);
  }
}

const resumen = `${datos.tiendas.length} tiendas, ${datos.zonas.length} zonas, ${datos.variedades.length} variedades, ${datos.bodegas.length} bodegas, ${datos.vinos.length} vinos`;
if (errores.length) {
  console.error(`Datos NO válidos (${resumen}):`);
  for (const e of errores) console.error(' - ' + e);
  process.exit(1);
}
console.log(`Datos válidos: ${resumen}`);
