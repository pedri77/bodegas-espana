// Índice de búsqueda generado en el build. Lo consume el buscador de la portada.
import { zonas, variedades, bodegas, vinos, zonaPorId, bodegaPorId, variedadPorId, tiposDeExperiencia, EXPERIENCIAS, FIGURAS, TIPOS } from '../lib/datos.js';

const limpiar = (t) => t.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9ñ ]+/g, ' ').replace(/\s+/g, ' ').trim();

export function GET() {
  const entradas = [
    ...zonas.map((z) => ({
      t: z.zona_padre ? 'Subzona' : 'Zona',
      n: z.nombre.split(' / ')[0],
      d: `${FIGURAS[z.figura]} · ${z.ccaa.join(', ')}`,
      u: `zonas/${z.id}/`,
      k: limpiar([z.nombre, FIGURAS[z.figura], z.figura, ...z.ccaa, ...(z.provincias ?? []), z.consejo_regulador?.municipio ?? ''].join(' ')),
    })),
    ...variedades.map((v) => ({
      t: 'Uva',
      n: v.nombre,
      d: [`Uva ${v.color}`, (v.sinonimos ?? []).map((s) => s.nombre).join(', ')].filter(Boolean).join(' · '),
      u: `variedades/${v.id}/`,
      k: limpiar([v.nombre, ...(v.sinonimos ?? []).map((s) => s.nombre)].join(' ')),
    })),
    ...bodegas.map((b) => ({
      t: 'Bodega',
      n: b.nombre,
      d: `${b.municipio}, ${b.provincia}`,
      u: `bodegas/${b.id}/`,
      k: limpiar([b.nombre, b.razon_social ?? '', ...(b.marcas ?? []), b.municipio, b.provincia, b.ccaa, ...(b.zonas ?? []).map((z) => zonaPorId.get(z)?.nombre ?? ''), ...tiposDeExperiencia(b).map((t) => EXPERIENCIAS[t])].join(' ')),
    })),
    ...vinos.map((v) => ({
      t: 'Vino',
      n: v.nombre,
      d: `${TIPOS[v.tipo]} · ${bodegaPorId.get(v.bodega)?.nombre ?? ''}`,
      u: `bodegas/${v.bodega}/`,
      k: limpiar([v.nombre, TIPOS[v.tipo], bodegaPorId.get(v.bodega)?.nombre ?? '', ...(v.variedades ?? []).map((x) => variedadPorId.get(x.variedad)?.nombre ?? '')].join(' ')),
    })),
  ];
  return new Response(JSON.stringify(entradas), { headers: { 'Content-Type': 'application/json' } });
}
