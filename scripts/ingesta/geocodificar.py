"""Coordenadas aproximadas para las bodegas que no las tienen, con Nominatim (OpenStreetMap, ODbL).

Uso:
  python3 -I scripts/ingesta/geocodificar.py descargar <cache.json>   [límite] [pausa]   # tanda de consultas (por defecto 250, una cada 3 s); se reanuda
  python3 -I scripts/ingesta/geocodificar.py descargar-cartociudad <cache.json> [límite] [pausa]   # lo que Nominatim no resolvió, con el geocodificador del IGN
  node scripts/centros-municipios.mjs <municipios.json>               # centro de cada término municipal (IGN, sin red)
  python3 -I scripts/ingesta/geocodificar.py aplicar <cache.json> <municipios.json>   # escribe coordenadas y precisión

Reglas:
- Solo se envía a Nominatim la dirección postal y el municipio ya publicados en la ficha; nunca nombres de personas.
- «direccion»: Nominatim encontró la calle o el edificio. «municipio»: centro del término municipal (IGN) o, si es un núcleo menor, de la localidad (Nominatim).
- Nominatim limita el uso: si empieza a rechazar peticiones se para y se sigue otro día; la caché se conserva.
- No se tocan las coordenadas que ya venían de la fuente de la bodega.
"""
import glob, json, re, subprocess, sys, time, urllib.parse, datetime, math, unicodedata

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


def descargar(ruta, limite='250', pausa='3'):
    """Tandas pequeñas y lentas: Nominatim corta el servicio si se le piden muchas seguidas. Primero las direcciones (los municipios ya salen del IGN)."""
    limite, pausa = int(limite), float(pausa)
    try:
        cache = json.load(open(ruta, encoding='utf-8'))
    except FileNotFoundError:
        cache = {}
    tareas = {}
    for _, lista in bodegas():
        for b in lista:
            if b.get('coordenadas') and b.get('coordenadas_precision') != 'municipio':
                continue
            if b.get('municipio'):
                tareas.setdefault(clave_municipio(b), {'q': ', '.join(x for x in [b['municipio'], b.get('provincia'), 'España'] if x), 'featureType': 'settlement'})
            if b.get('direccion') and b.get('municipio') and len(calle(b['direccion'], b['municipio'])) >= 5:
                tareas.setdefault(clave_direccion(b), {'street': calle(b['direccion'], b['municipio']), 'city': b['municipio'], **({'county': b['provincia']} if b.get('provincia') else {}), 'country': 'España'})
    faltan = sorted((k for k in tareas if k not in cache), key=lambda k: k[0] != 'd')[:limite]
    print(f'{len(tareas)} consultas, {len(faltan)} por hacer', flush=True)
    for i, k in enumerate(faltan, 1):
        try:
            cache[k] = pedir(tareas[k])
        except Exception as e:  # Nominatim ha dejado de responder: se para y se sigue otro día
            print('fallo', k, e, '— se detiene la tanda', flush=True)
            break
        if i % 25 == 0 or i == len(faltan):
            json.dump(cache, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False)
            print(f'{i}/{len(faltan)}', flush=True)
        time.sleep(pausa)
    json.dump(cache, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False)


def pedir_cartociudad(via, municipio, provincia):
    """Geocodificador oficial del IGN/CNIG (CartoCiudad, CC BY 4.0 scne.es). Solo vale si reconoce el portal o la vía en ese mismo municipio."""
    url = 'https://www.cartociudad.es/geocoder/api/geocoder/find?' + urllib.parse.urlencode({'q': ', '.join(x for x in [via, municipio, provincia] if x)})
    r = subprocess.run(['curl', '-sS', '-m', '30', '-A', AGENTE, url], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    if not r.stdout.strip():
        return None
    x = json.loads(r.stdout)
    if not x or x.get('type') not in ('portal', 'callejero') or norm(x.get('muni') or '') != norm(municipio) or x.get('lat') is None:
        return None
    return {'lon': round(float(x['lng']), 5), 'lat': round(float(x['lat']), 5), 'categoria': x['type'], 'tipo': x.get('tip_via'), 'nombre': x.get('address'), 'proveedor': 'cartociudad'}


def descargar_cartociudad(ruta, limite='2000', pausa='1'):
    """Direcciones que Nominatim no resolvió o no llegó a responder. La caché es la misma."""
    limite, pausa = int(limite), float(pausa)
    cache = json.load(open(ruta, encoding='utf-8'))
    tareas = {}
    for _, lista in bodegas():
        for b in lista:
            if b.get('coordenadas') and b.get('coordenadas_precision') != 'municipio':
                continue
            if b.get('direccion') and b.get('municipio') and len(calle(b['direccion'], b['municipio'])) >= 5:
                tareas.setdefault(clave_direccion(b), (calle(b['direccion'], b['municipio']), b['municipio'], b.get('provincia')))
    hechas = cache.setdefault('_cartociudad', [])
    faltan = [k for k in sorted(tareas) if k not in hechas and (not cache.get(k) or cache[k].get('categoria') in SOLO_LOCALIDAD)][:limite]
    print(f'{len(tareas)} direcciones, {len(faltan)} por consultar', flush=True)
    # El servicio tarda varios segundos por consulta: cuatro a la vez, sin más prisa.
    from concurrent.futures import ThreadPoolExecutor

    def una(k):
        try:
            return k, pedir_cartociudad(*tareas[k]), None
        except Exception as e:
            return k, None, e

    n = fallos = 0
    with ThreadPoolExecutor(4) as hilos:
        for i, (k, x, error) in enumerate(hilos.map(una, faltan), 1):
            if error:
                fallos += 1
                continue
            hechas.append(k)
            if x:
                cache[k] = x
                n += 1
            elif k not in cache:
                cache[k] = None
            if i % 50 == 0 or i == len(faltan):
                json.dump(cache, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False)
                print(f'{i}/{len(faltan)} · {n} resueltas · {fallos} fallos', flush=True)
    json.dump(cache, open(ruta, 'w', encoding='utf-8'), ensure_ascii=False)


def km(a, b):
    rad = math.pi / 180
    h = math.sin((b[1] - a[1]) * rad / 2) ** 2 + math.cos(a[1] * rad) * math.cos(b[1] * rad) * math.sin((b[0] - a[0]) * rad / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def dentro(p):
    return p and ESPANA[0] <= p['lon'] <= ESPANA[2] and ESPANA[1] <= p['lat'] <= ESPANA[3]


def norm(t):
    t = ''.join(x for x in unicodedata.normalize('NFD', t) if unicodedata.category(x) != 'Mn').lower()
    return re.sub(r'[^a-z0-9ñ]+', ' ', t).strip()


def aplicar(ruta, ruta_municipios):
    """ruta_municipios: salida de scripts/centros-municipios.mjs (centro de cada término municipal, geometría del IGN)."""
    cache = json.load(open(ruta, encoding='utf-8'))
    ign = json.load(open(ruta_municipios, encoding='utf-8'))
    cuenta = {'direccion': 0, 'municipio (IGN)': 0, 'municipio (OSM)': 0, 'sin resultado': 0}
    for f, lista in bodegas():
        cambio = False
        for b in lista:
            # Las coordenadas de origen y las ya afinadas por dirección no se tocan; las de localidad pueden mejorar.
            if b.get('coordenadas') and b.get('coordenadas_precision') != 'municipio':
                continue
            previa = b.get('coordenadas_precision')
            prov = ign['provincias'].get(norm(b.get('provincia') or ''))
            centro = ign['centros'].get(f"{norm(b['municipio'])}|{prov}") if b.get('municipio') and prov else None
            m = cache.get(clave_municipio(b)) if b.get('municipio') else None
            d = cache.get(clave_direccion(b)) if b.get('direccion') and b.get('municipio') else None
            m = m if dentro(m) else None
            ref = centro or ([m['lon'], m['lat']] if m else None)
            # La calle solo vale si Nominatim reconoció algo más fino que la localidad y cae cerca de ella.
            fina = dentro(d) and d['categoria'] not in SOLO_LOCALIDAD and (ref is None or km((d['lon'], d['lat']), ref) <= 20)
            if fina:
                punto, precision, clave = [d['lon'], d['lat']], 'direccion', 'direccion'
                if d.get('proveedor') == 'cartociudad':
                    que, url = 'geocodificación de la dirección publicada (CartoCiudad, CC BY 4.0 scne.es)', 'https://www.cartociudad.es/'
                else:
                    que, url = 'geocodificación de la dirección publicada (Nominatim, © colaboradores de OpenStreetMap)', 'https://nominatim.openstreetmap.org/'
            elif centro:
                punto, precision, que, clave = centro, 'municipio', 'centro del término municipal, no la bodega (geometría del IGN, vía es-atlas)', 'municipio (IGN)'
                url = 'https://github.com/martgnz/es-atlas'
            elif m:
                punto, precision, que, clave = [m['lon'], m['lat']], 'municipio', 'centro de la localidad, no la bodega (Nominatim, © colaboradores de OpenStreetMap)', 'municipio (OSM)'
                url = 'https://nominatim.openstreetmap.org/'
            else:
                cuenta['sin resultado'] += 1
                continue
            if previa == 'municipio' and precision == 'municipio':
                continue
            b['fuentes'] = [f for f in b.get('fuentes', []) if not f['que'].startswith('coordenadas aproximadas')]
            b['coordenadas'] = punto
            b['coordenadas_precision'] = precision
            b.setdefault('fuentes', []).append({'url': url, 'fecha': HOY, 'que': 'coordenadas aproximadas: ' + que})
            cuenta[clave] += 1
            cambio = True
        if cambio:
            json.dump(lista, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
            open(f, 'a', encoding='utf-8').write('\n')
    print(cuenta)


if __name__ == '__main__':
    {'descargar': descargar, 'descargar-cartociudad': descargar_cartociudad, 'aplicar': aplicar}[sys.argv[1]](*sys.argv[2:])
