"""Coordenadas aproximadas para las bodegas que no las tienen, con Nominatim (OpenStreetMap, ODbL).

Uso:
  python3 -I scripts/ingesta/geocodificar.py descargar <cache.json>   # consulta lo que falte (1 petición cada 1,1 s; se puede reanudar)
  python3 -I scripts/ingesta/geocodificar.py aplicar <cache.json>     # escribe coordenadas y precisión en data/bodegas/*.json

Reglas:
- Solo se envía a Nominatim la dirección postal y el municipio ya publicados en la ficha; nunca nombres de personas.
- «direccion»: Nominatim encontró la calle o el edificio. «municipio»: solo el centro de la localidad.
- No se tocan las coordenadas que ya venían de la fuente de la bodega.
"""
import glob, json, re, subprocess, sys, time, urllib.parse, datetime, math

AGENTE = 'bodegas-espana/0.1 (https://github.com/pedri77/bodegas-espana)'
BASE = 'https://nominatim.openstreetmap.org/search?'
HOY = datetime.date.today().isoformat()
# Lo que Nominatim devuelve cuando solo ha reconocido la localidad y no la calle
SOLO_LOCALIDAD = {'boundary', 'place'}
ESPANA = (-18.3, 27.5, 4.5, 43.9)


def bodegas():
    for f in sorted(glob.glob('data/bodegas/*.json')):
        yield f, json.load(open(f, encoding='utf-8'))


def calle(direccion, municipio):
    """Se queda con la vía y el número: quita código postal, localidad y apartados."""
    d = re.sub(r'\b\d{5}\b.*$', '', direccion).strip(' ,.-')
    d = re.sub(r'(?i)\bapartado( de correos)?\s*\d+', '', d)
    if municipio and d.lower().endswith(municipio.lower()):
        d = d[: -len(municipio)].strip(' ,.-')
    d = re.sub(r'(?i)^c/\s*', 'Calle ', d)
    d = re.sub(r'(?i)^(ctra|crta)\.?\s+', 'Carretera ', d)
    d = re.sub(r'(?i)^avda?\.?\s+', 'Avenida ', d)
    d = re.sub(r'(?i)^pza?\.?\s+', 'Plaza ', d)
    d = re.sub(r'(?i)\bs/n\b', '', d).strip(' ,.-')
    return d


def clave_municipio(b):
    return f"m|{b['municipio']}|{b.get('provincia', '')}"


def clave_direccion(b):
    return f"d|{calle(b['direccion'], b.get('municipio'))}|{b.get('municipio', '')}|{b.get('provincia', '')}"


def pedir(parametros):
    url = BASE + urllib.parse.urlencode({**parametros, 'format': 'jsonv2', 'limit': 1, 'countrycodes': 'es'})
    r = subprocess.run(['curl', '-sS', '-m', '30', '-A', AGENTE, url], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    datos = json.loads(r.stdout)
    if not datos:
        return None
    x = datos[0]
    return {'lon': round(float(x['lon']), 5), 'lat': round(float(x['lat']), 5), 'categoria': x.get('category'), 'tipo': x.get('type'), 'nombre': x.get('display_name')}


def descargar(ruta):
    try:
        cache = json.load(open(ruta, encoding='utf-8'))
    except FileNotFoundError:
        cache = {}
    tareas = {}
    for _, lista in bodegas():
        for b in lista:
            if b.get('coordenadas'):
                continue
            if b.get('municipio'):
                tareas.setdefault(clave_municipio(b), {'q': ', '.join(x for x in [b['municipio'], b.get('provincia'), 'España'] if x), 'featureType': 'settlement'})
            if b.get('direccion') and b.get('municipio') and len(calle(b['direccion'], b['municipio'])) >= 5:
                tareas.setdefault(clave_direccion(b), {'street': calle(b['direccion'], b['municipio']), 'city': b['municipio'], **({'county': b['provincia']} if b.get('provincia') else {}), 'country': 'España'})
    faltan = [k for k in tareas if k not in cache]
    print(f'{len(tareas)} consultas, {len(faltan)} por hacer', flush=True)
    for i, k in enumerate(faltan, 1):
        try:
            cache[k] = pedir(tareas[k])
        except Exception as e:  # se reintenta en la siguiente ejecución
            print('fallo', k, e, flush=True)
            time.sleep(5)
            continue
        if i % 25 == 0 or i == len(faltan):
            json.dump(cache, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False)
            print(f'{i}/{len(faltan)}', flush=True)
        time.sleep(1.1)
    json.dump(cache, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False)


def km(a, b):
    rad = math.pi / 180
    h = math.sin((b[1] - a[1]) * rad / 2) ** 2 + math.cos(a[1] * rad) * math.cos(b[1] * rad) * math.sin((b[0] - a[0]) * rad / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def dentro(p):
    return p and ESPANA[0] <= p['lon'] <= ESPANA[2] and ESPANA[1] <= p['lat'] <= ESPANA[3]


def aplicar(ruta):
    cache = json.load(open(ruta, encoding='utf-8'))
    cuenta = {'direccion': 0, 'municipio': 0, 'sin resultado': 0}
    for f, lista in bodegas():
        cambio = False
        for b in lista:
            if b.get('coordenadas'):
                continue
            m = cache.get(clave_municipio(b)) if b.get('municipio') else None
            d = cache.get(clave_direccion(b)) if b.get('direccion') and b.get('municipio') else None
            m = m if dentro(m) else None
            # La calle solo vale si Nominatim reconoció algo más fino que la localidad y cae cerca de ella.
            fina = dentro(d) and d['categoria'] not in SOLO_LOCALIDAD and (m is None or km((d['lon'], d['lat']), (m['lon'], m['lat'])) <= 20)
            elegido, precision = (d, 'direccion') if fina else (m, 'municipio') if m else (None, None)
            if not elegido:
                cuenta['sin resultado'] += 1
                continue
            b['coordenadas'] = [elegido['lon'], elegido['lat']]
            b['coordenadas_precision'] = precision
            b.setdefault('fuentes', []).append({
                'url': 'https://nominatim.openstreetmap.org/',
                'fecha': HOY,
                'que': 'coordenadas aproximadas: ' + ('geocodificación de la dirección publicada' if precision == 'direccion' else 'centro de la localidad, no la bodega') + ' (© colaboradores de OpenStreetMap)',
            })
            cuenta[precision] += 1
            cambio = True
        if cambio:
            json.dump(lista, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
            open(f, 'a', encoding='utf-8').write('\n')
    print(cuenta)


if __name__ == '__main__':
    {'descargar': descargar, 'aplicar': aplicar}[sys.argv[1]](sys.argv[2])
