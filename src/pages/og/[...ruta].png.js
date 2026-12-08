// Imagen para compartir (Open Graph, 1200×630) de la portada y de cada ficha. Se genera en el build con sharp, sin servicios externos.
import sharp from 'sharp';
import { existsSync } from 'node:fs';
import { join } from 'node:path';
import { zonas, variedades, bodegas, zonaPorId, lugarDe, zonasDeVariedad, FIGURAS } from '../../lib/datos.js';
import { comunidades, fronteras, viewBox } from '../../lib/mapa.js';
import puntos from '../../lib/puntos.generado.json';

const esc = (t) => String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
// Parte el título en líneas de un ancho máximo aproximado (en caracteres) y como mucho tres líneas.
const partir = (texto, ancho) => {
  const lineas = [];
  for (const palabra of texto.split(/\s+/)) {
    const ultima = lineas.at(-1);
    if (ultima != null && (ultima + ' ' + palabra).length <= ancho) lineas[lineas.length - 1] = ultima + ' ' + palabra;
    else lineas.push(palabra);
  }
  if (lineas.length > 3) { lineas.length = 3; lineas[2] = lineas[2].replace(/.{0,2}$/, '…'); }
  return lineas;
};
const FUENTE = "'DejaVu Sans Condensed','Liberation Sans Narrow','Arial Narrow','DejaVu Sans',Arial,sans-serif";
const MONO = "'DejaVu Sans Mono','Liberation Mono',monospace";
const [vx, vy, vw, vh] = viewBox.split(' ').map(Number);

function svg({ antetitulo, titulo, pie, ccaa = [], punto, conFondo }) {
  const largo = titulo.length;
  const ancho = largo > 44 ? 24 : largo > 26 ? 19 : 15;
  const lineas = partir(titulo.toUpperCase(), ancho);
  const masLarga = Math.max(...lineas.map((l) => l.length));
  const cuerpo = Math.min(lineas.length === 1 ? 112 : lineas.length === 2 ? 94 : 76, Math.floor(1150 / masLarga));
  const alto = cuerpo * 1.04;
  const y0 = 330 - ((lineas.length - 1) * alto) / 2;
  const marcadas = new Set(ccaa);
  const escala = 430 / vw;
  const mapa = conFondo ? '' : `<g transform="translate(730 ${150 + (330 - vh * escala) / 2}) scale(${escala}) translate(${-vx} ${-vy})" opacity=".95">
    ${comunidades.map((c) => `<path d="${c.d}" fill="${marcadas.has(c.nombre) ? '#963550' : '#2b1924'}"/>`).join('')}
    <path d="${fronteras}" fill="none" stroke="#170d14" stroke-width="1.4"/>
    ${punto ? `<circle cx="${punto[0]}" cy="${punto[1]}" r="15" fill="none" stroke="#ebd27a" stroke-width="2" opacity=".6"/><circle cx="${punto[0]}" cy="${punto[1]}" r="7" fill="#ebd27a" stroke="#170d14" stroke-width="2"/>` : ''}
  </g>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630">
  <defs><linearGradient id="v" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#170d14" stop-opacity="${conFondo ? 0.93 : 1}"/><stop offset=".62" stop-color="#170d14" stop-opacity="${conFondo ? 0.72 : 1}"/><stop offset="1" stop-color="#170d14" stop-opacity="${conFondo ? 0.25 : 1}"/></linearGradient></defs>
  <rect width="1200" height="630" fill="url(#v)"/>
  ${mapa}
  <rect x="64" y="64" width="72" height="8" fill="#e8607a"/>
  <text x="64" y="128" font-family="${MONO}" font-size="25" letter-spacing="2" fill="#e8607a">${esc(antetitulo.toUpperCase())}</text>
  ${lineas.map((l, i) => `<text x="62" y="${y0 + i * alto}" font-family="${FUENTE}" font-weight="700" font-size="${cuerpo}" fill="#f4ece7">${esc(l)}</text>`).join('')}
  <text x="64" y="528" font-family="${FUENTE}" font-size="32" fill="#d9cbd1">${esc(pie)}</text>
  <text x="64" y="580" font-family="${MONO}" font-size="21" letter-spacing="2" fill="#ebd27a">BODEGAS DE ESPAÑA · DATOS ABIERTOS CON FUENTE</text>
</svg>`;
}

const corta = (t, n) => (t.length > n ? t.slice(0, n - 1).trimEnd() + '…' : t);
const etiquetaZona = (z) => (z.figura === 'subzona' ? 'Subzona' : z.figura === 'VT' ? 'Vino de la Tierra' : z.figura === 'VP' ? 'Vino de Pago' : z.figura);

export function getStaticPaths() {
  return [
    { params: { ruta: 'portada' }, props: { antetitulo: 'Registro oficial completo', titulo: 'Todas las bodegas de España', pie: `${zonas.filter((z) => !z.zona_padre).length} zonas · ${bodegas.length.toLocaleString('es-ES')} bodegas · ${variedades.length} uvas`, ccaa: comunidades.map((c) => c.nombre) } },
    ...zonas.map((z) => ({ params: { ruta: `zonas/${z.id}` }, props: { antetitulo: `${FIGURAS[z.figura]} · ${z.sello_ue}`, titulo: z.nombre.split(' / ')[0], pie: corta(z.ccaa.join(', '), 60), ccaa: z.ccaa, punto: puntos[`zona:${z.id}`], fondo: z.id } })),
    ...variedades.map((v) => { const zs = zonasDeVariedad(v.id); return { params: { ruta: `variedades/${v.id}` }, props: { antetitulo: `Uva ${v.color}`, titulo: v.nombre, pie: zs.length === 1 ? 'Autorizada en 1 zona' : `Autorizada en ${zs.length} zonas`, ccaa: [...new Set(zs.flatMap((x) => x.zona.ccaa))] } }; }),
    ...bodegas.map((b) => {
      const z = zonaPorId.get((b.zonas ?? [])[0]);
      const p = z?.zona_padre ? zonaPorId.get(z.zona_padre) : null;
      return { params: { ruta: `bodegas/${b.id}` }, props: { antetitulo: corta(z ? `Bodega · ${etiquetaZona(p ?? z)} ${(p ?? z).nombre.split(' / ')[0]}` : 'Bodega', 46), titulo: b.nombre, pie: corta(lugarDe(b) || b.ccaa, 60), ccaa: [b.ccaa], punto: puntos[b.id] } };
    }),
  ];
}

export async function GET({ props }) {
  const fondo = props.fondo ? join(process.cwd(), 'public/img/zonas', `${props.fondo}.webp`) : null;
  const conFondo = fondo != null && existsSync(fondo);
  const capa = Buffer.from(svg({ ...props, conFondo }));
  const imagen = conFondo ? sharp(fondo).resize(1200, 630, { fit: 'cover' }).composite([{ input: capa }]) : sharp(capa);
  const png = await imagen.png({ palette: true, colours: conFondo ? 128 : 48, effort: 3 }).toBuffer();
  return new Response(png, { headers: { 'Content-Type': 'image/png' } });
}
