// Carga de datos en tiempo de build. Toda página lee de aquí.
import meta from '../../data/meta.json';
import zonasRaw from '../../data/zonas.json';
import variedadesRaw from '../../data/variedades.json';
import tiendasRaw from '../../data/tiendas.json';

const juntar = (mods) => Object.keys(mods).sort().flatMap((k) => mods[k].default);
const bodegasRaw = juntar(import.meta.glob('../../data/bodegas/*.json', { eager: true }));
const vinosRaw = juntar(import.meta.glob('../../data/vinos/*.json', { eager: true }));

const porNombre = (a, b) => a.nombre.localeCompare(b.nombre, 'es');

export { meta };
export const zonas = [...zonasRaw].sort(porNombre);
export const variedades = [...variedadesRaw].sort(porNombre);
export const bodegas = [...bodegasRaw].sort(porNombre);
export const vinos = [...vinosRaw].sort(porNombre);

const indice = (lista) => new Map(lista.map((x) => [x.id, x]));
export const zonaPorId = indice(zonas);
export const variedadPorId = indice(variedades);
export const bodegaPorId = indice(bodegas);

export const zonasPrincipales = zonas.filter((z) => !z.zona_padre);
export const subzonasDe = (id) => zonas.filter((z) => z.zona_padre === id);
export const bodegasDeZona = (id) => {
  const propias = new Set([id, ...subzonasDe(id).map((s) => s.id)]);
  return bodegas.filter((b) => (b.zonas ?? []).some((z) => propias.has(z)));
};
export const vinosDeBodega = (id) => vinos.filter((v) => v.bodega === id);
export const zonasDeVariedad = (id) =>
  zonas
    .map((z) => ({ zona: z, uso: (z.variedades ?? []).find((v) => v.variedad === id) }))
    .filter((x) => x.uso);

export const zonasPorCcaa = () => {
  const grupos = new Map();
  for (const z of zonasPrincipales) {
    for (const c of z.ccaa) {
      if (!grupos.has(c)) grupos.set(c, []);
      grupos.get(c).push(z);
    }
  }
  return [...grupos.entries()].sort((a, b) => a[0].localeCompare(b[0], 'es'));
};

export const FIGURAS = {
  VP: 'Vino de Pago',
  DOCa: 'Denominación de Origen Calificada',
  DO: 'Denominación de Origen',
  VC: 'Vino de Calidad',
  VT: 'Vino de la Tierra',
  subzona: 'Subzona',
  'sin-ig': 'Sin indicación geográfica',
};
export const TIPOS = {
  tinto: 'Tinto', blanco: 'Blanco', rosado: 'Rosado',
  espumoso: 'Espumoso', generoso: 'Generoso', dulce: 'Dulce',
};
export const CRIANZAS = {
  joven: 'Joven', roble: 'Roble', crianza: 'Crianza', reserva: 'Reserva',
  'gran-reserva': 'Gran Reserva', 'sin-mencion': 'Sin mención de crianza', otra: 'Otra crianza', 'sin-dato': 'Crianza sin dato',
};
export const GUIAS = { parker: 'Parker', penin: 'Peñín' };
export const DETALLES = { basico: 'Ficha básica', medio: 'Ficha media', completo: 'Ficha completa' };

const base = import.meta.env.BASE_URL.replace(/\/$/, '');
export const url = (ruta = '/') => `${base}${ruta.startsWith('/') ? ruta : '/' + ruta}`;
export const nombreVariedad = (uso) => {
  const v = variedadPorId.get(uso.variedad);
  const nombre = v ? v.nombre : uso.variedad;
  return uso.nombre_local && uso.nombre_local !== nombre ? `${uso.nombre_local} (${nombre})` : nombre;
};
export const REPO = 'https://github.com/pedri77/bodegas-espana';

export const numero = (n, decimales = 0) =>
  new Intl.NumberFormat('es-ES', { useGrouping: 'always', maximumFractionDigits: decimales }).format(n);
export const vinosDeZona = (id) => {
  const propias = new Set([id, ...subzonasDe(id).map((s) => s.id)]);
  return vinos.filter((v) => v.zona && propias.has(v.zona));
};
export const nombreFuente = (f) => {
  try { return new URL(f.url).hostname.replace(/^www\./, ''); } catch { return f.url; }
};
export const figuraDeVino = (v) => {
  if (!v.zona) return v.verificado ? FIGURAS[v.figura] : 'Figura sin confirmar';
  const z = zonaPorId.get(v.zona);
  const padre = z?.zona_padre ? zonaPorId.get(z.zona_padre) : null;
  return padre ? `${v.figura} ${padre.nombre} · ${z.nombre}` : `${v.figura} ${z?.nombre ?? ''}`.trim();
};
export const crianzaDe = (v) =>
  v.barrica_meses
    ? `${v.crianza === 'otra' ? '' : CRIANZAS[v.crianza] + ', '}${v.barrica_meses} meses en barrica`
    : CRIANZAS[v.crianza];
// Qué le falta a una ficha de bodega, según sus datos reales.
export const faltaDe = (b) => {
  const vs = vinosDeBodega(b.id);
  const falta = [
    vs.length === 0 ? 'vinos' : b.detalle !== 'completo' ? 'el catálogo completo' : null,
    (b.experiencias ?? []).length === 0 ? 'experiencias' : null,
    b.coordenadas && b.coordenadas_precision !== 'municipio' ? null : 'coordenadas precisas',
    vs.some((v) => (v.puntuaciones ?? []).length > 0) ? null : 'puntuaciones',
  ].filter(Boolean);
  if (falta.length === 0) return 'datos completos';
  const lista = falta.length > 1 ? `${falta.slice(0, -1).join(', ')} y ${falta.at(-1)}` : falta[0];
  return `${falta.length === 1 && falta[0] === 'el catálogo completo' ? 'falta' : 'faltan'} ${lista}`;
};
// Lugar de una bodega: municipio y provincia, o solo provincia si el municipio no consta.
export const lugarDe = (b) => [b.municipio, b.provincia].filter(Boolean).join(', ');
export const NIVEL = { basico: 1, medio: 2, completo: 3 };
export const FALTA = {
  basico: 'faltan vinos, experiencias y puntuaciones',
  medio: 'faltan el catálogo completo y las puntuaciones',
  completo: 'catálogo y datos completos',
};

// --- Experiencias y compra ---
export const tiendaPorId = new Map(tiendasRaw.map((t) => [t.id, t]));
export const EXPERIENCIAS = {
  visita: 'Visita', cata: 'Cata', restaurante: 'Restaurante', alojamiento: 'Alojamiento',
  tienda: 'Tienda', eventos: 'Eventos', otra: 'Otra experiencia',
};
export const tiposDeExperiencia = (b) => [...new Set((b.experiencias ?? []).map((e) => e.tipo))];
// El enlace se guarda limpio en los datos. El código de afiliado se añade aquí, desde data/tiendas.json.
export const enlaceCompra = (c) => {
  const t = tiendaPorId.get(c.tienda);
  const a = t?.afiliacion;
  if (!a?.activa) return { href: c.url, afiliado: false, tienda: t?.nombre ?? c.tienda };
  const u = new URL(c.url);
  u.searchParams.set(a.parametro, a.valor);
  return { href: u.toString(), afiliado: true, tienda: t.nombre };
};
export const hayAfiliacion = tiendasRaw.some((t) => t.afiliacion?.activa);

// Bodegas cercanas a una dada: por distancia si tiene coordenadas; si no, las de su municipio; si no, las de su zona.
const conCoordenadas = bodegas.filter((b) => Array.isArray(b.coordenadas));
const km = ([lon1, lat1], [lon2, lat2]) => {
  const rad = Math.PI / 180;
  const a = Math.sin(((lat2 - lat1) * rad) / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(((lon2 - lon1) * rad) / 2) ** 2;
  return 12742 * Math.asin(Math.sqrt(a));
};
const porMunicipio = new Map();
for (const b of bodegas) if (b.municipio) { const k = `${b.municipio}|${b.provincia ?? ''}`; porMunicipio.set(k, [...(porMunicipio.get(k) ?? []), b]); }
export const cercanasDe = (b, n = 6) => {
  if (Array.isArray(b.coordenadas)) {
    // Si alguna de las dos está situada solo por su localidad, la distancia es orientativa: se redondea y no se da por debajo de 1 km.
    const lista = conCoordenadas.filter((x) => x.id !== b.id).map((x) => {
      const d = km(b.coordenadas, x.coordenadas);
      const aprox = b.coordenadas_precision === 'municipio' || x.coordenadas_precision === 'municipio';
      return { b: x, d, km: aprox && d < 1 ? null : d, aprox };
    }).sort((x, y) => x.d - y.d).slice(0, n);
    if (lista.length) return { criterio: 'distancia', lista };
  }
  const vecinas = b.municipio ? (porMunicipio.get(`${b.municipio}|${b.provincia ?? ''}`) ?? []).filter((x) => x.id !== b.id) : [];
  if (vecinas.length) return { criterio: 'municipio', lista: vecinas.slice(0, n).map((x) => ({ b: x })) };
  const zona = (b.zonas ?? [])[0];
  return { criterio: 'zona', lista: zona ? bodegasDeZona(zona).filter((x) => x.id !== b.id).slice(0, n).map((x) => ({ b: x })) : [] };
};
