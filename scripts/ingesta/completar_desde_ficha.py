"""Completa la web y el municipio de las bodegas desde su ficha individual en la web del Consejo Regulador.

Uso:
  python3 -I scripts/ingesta/completar_desde_ficha.py descargar <carpeta>                 # baja las fichas que faltan (un dominio tras otro, con pausa)
  python3 -I scripts/ingesta/completar_desde_ficha.py aplicar <carpeta> <nombres.json>    # rellena solo lo que falta

Vale para las bodegas cuya fuente es una página propia en la web del Consejo (una URL que no comparte con ninguna otra bodega).
- Web: el primer enlace externo de la ficha que no sea una red social ni un enlace repetido en muchas fichas del mismo sitio.
- Municipio: se busca en las líneas con código postal un municipio que exista en la provincia de ese código postal
  (nombres.json: código INE -> nombre, de es-atlas/IGN). Si no hay coincidencia segura, se deja vacío.
  python3 -I scripts/ingesta/completar_desde_ficha.py descargar-webs <carpeta>            # portada y contacto de la web propia de las bodegas sin municipio
  python3 -I scripts/ingesta/completar_desde_ficha.py aplicar-webs <carpeta> <nombres.json>
No se cargan teléfono, correo ni calle.
"""
import collections, glob, hashlib, html, json, re, subprocess, sys, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

AGENTE = "bodegas-espana/0.1 (https://github.com/pedri77/bodegas-espana)"
NO_WEB = re.compile(r"facebook|instagram|twitter|//x\.com|youtube|youtu\.be|linkedin|google|whatsapp|wa\.me|tripadvisor|pinterest|tiktok|vimeo|apple\.com|goo\.gl|bit\.ly|wordpress|w3\.org|schema\.org|gstatic|cookie|addtoany|//t\.me|gmpg\.org|typekit|browsehappy|printfriendly|foodswinesfromspain|vinosdo\.wine|cloudflare|jquery|fonts\.|gravatar|\.(css|js|png|jpg|jpeg|svg|pdf|webp)(\?|$)|booking\.com|airbnb|wikipedia|mapa\.gob|europa\.eu|juntade|xunta|gencat|\.gob\.es|turismo|wine-searcher|vivino|voravins|8webs|guiasayago|15bodegas|clubcuvee|search|@")


CAPITALES = {"pontevedra", "ourense", "lugo", "a coruna", "leon", "zamora", "salamanca", "valladolid", "burgos", "soria", "segovia", "avila", "palencia", "madrid", "toledo", "cuenca", "albacete", "ciudad real", "guadalajara", "caceres", "badajoz", "huelva", "sevilla", "cadiz", "cordoba", "malaga", "jaen", "granada", "almeria", "murcia", "alicante", "valencia", "castellon de la plana", "tarragona", "barcelona", "girona", "lleida", "huesca", "zaragoza", "teruel", "pamplona", "logrono", "vitoria gasteiz", "bilbao", "donostia", "santander", "oviedo", "palma", "las palmas de gran canaria", "santa cruz de tenerife"}


def dominio(u):
    return re.sub(r"^www\.", "", re.match(r"https?://([^/]+)", u).group(1))


def plano(s):
    s = "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(ch) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9ñç]+", " ", s).split())


def pendientes():
    todas = [(f, b) for f in sorted(glob.glob("data/bodegas/*.json")) for b in json.loads(Path(f).read_text(encoding="utf-8"))]
    veces = collections.Counter(x["url"] for _, b in todas for x in b["fuentes"])
    for f, b in todas:
        if b.get("web") and b.get("municipio"):
            continue
        u = next((x["url"] for x in b["fuentes"] if veces[x["url"]] == 1 and re.match(r"https?://[^/]+/.+", x["url"]) and not x["url"].lower().endswith(".pdf")), None)
        if u:
            yield f, b["id"], u


def ruta(carpeta, u):
    return Path(carpeta) / dominio(u) / (hashlib.sha1(u.encode()).hexdigest()[:16] + ".html")


def descargar(carpeta):
    por_dominio = collections.defaultdict(list)
    for _, _, u in pendientes():
        if not ruta(carpeta, u).exists():
            por_dominio[dominio(u)].append(u)
    print({d: len(v) for d, v in por_dominio.items()}, flush=True)

    def uno(d):
        robots = subprocess.run(["curl", "-sS", "-L", "-m", "20", "-A", AGENTE, f"https://{d}/robots.txt"], capture_output=True, text=True, errors="replace").stdout
        if re.search(r"(?im)^user-agent:\s*\*\s*$(\n(?!user-agent).*)*?\ndisallow:\s*/\s*$", robots):
            return d, "robots.txt lo excluye", 0
        n = 0
        for u in por_dominio[d]:
            r = ruta(carpeta, u)
            r.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(["curl", "-sS", "-L", "-m", "40", "-A", AGENTE, "-o", str(r), u], capture_output=True)
            n += r.exists()
            time.sleep(1)
        return d, "ok", n

    with ThreadPoolExecutor(12) as hilos:
        for res in hilos.map(uno, list(por_dominio)):
            print(res, flush=True)


def leer(u, s):
    x = re.sub(r"<(script|style|header|footer|nav)[^>]*>.*?</\1>", "", s, flags=re.S)
    propio = dominio(u).split(".")[-2]
    enlaces = [l for l in dict.fromkeys(re.findall(r'href="(https?://[^"\s]+)"', x)) if propio not in dominio(l) and not NO_WEB.search(l)]
    lineas = [re.sub(r"\s+", " ", l).strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", x)).split("\n")]
    return enlaces, [l for l in lineas if re.search(r"\b\d{5}\b", l) and len(l) < 200]


def aplicar(carpeta, nombres):
    ine = json.loads(Path(nombres).read_text(encoding="utf-8"))
    por_prov = collections.defaultdict(dict)
    for codigo, nombre in ine.items():
        for variante in re.split(r"\s*/\s*", nombre):  # nombres bilingües: vale cualquiera de las dos formas
            m = re.match(r"^(.*), (El|La|Los|Las|Els|Les|L'|O|A|Os|As)$", variante)
            if m:
                variante = (m.group(2) + " " + m.group(1)).replace("' ", "'")
            por_prov[codigo[:2]][plano(variante)] = variante
    tareas = list(pendientes())
    paginas = {}
    for _, _, u in tareas:
        r = ruta(carpeta, u)
        if r.exists() and r.stat().st_size > 2000:
            paginas[u] = leer(u, r.read_text(encoding="utf-8", errors="replace"))
    # enlaces que salen en muchas fichas del mismo sitio: son del propio sitio (patrocinadores, pie), no de la bodega
    frec, total = collections.Counter(), collections.Counter()
    for u, (enlaces, _) in paginas.items():
        total[dominio(u)] += 1
        for l in set(dominio(e) for e in enlaces):
            frec[(dominio(u), l)] += 1
    # lo mismo con las líneas de dirección: la que se repite en varias fichas es la sede del Consejo, no la de la bodega
    frec_linea = collections.Counter((dominio(u), plano(l)) for u, (_, lineas) in paginas.items() for l in set(lineas))
    cambios = collections.defaultdict(dict)
    for f, i, u in tareas:
        if u not in paginas:
            continue
        enlaces, lineas = paginas[u]
        d = dominio(u)
        web = next((e for e in enlaces if frec[(d, dominio(e))] <= max(2, total[d] * 0.08)), None)
        mun = None
        for l in lineas:
            if frec_linea[(d, plano(l))] > 1:
                continue
            texto = plano(re.sub(r"\([^)]*\)", " ", l))  # la provincia suele ir entre paréntesis: no es el municipio
            for m in re.finditer(r"\b(\d{5})\b", texto):
                tras, antes = texto[m.end():], texto[:m.start()]
                cand = []
                for k, v in por_prov.get(m.group(1)[:2], {}).items():
                    if len(k) < 3:
                        continue
                    x = re.search(r"\b" + re.escape(k) + r"\b", tras)
                    if x:
                        cand.append((0, x.start(), -len(k), v))  # el más cercano después del código postal
                    else:
                        y = [z.end() for z in re.finditer(r"\b" + re.escape(k) + r"\b", antes)]
                        if y:
                            cand.append((1, len(antes) - y[-1], -len(k), v))
                if cand:
                    mun = min(cand)[3]
                    if plano(mun) in CAPITALES:  # puede ser la provincia escrita tras el municipio: solo vale si no hay otro candidato antes
                        otros = [c for c in cand if c[0] == 1 and plano(c[3]) not in CAPITALES]
                        mun = min(otros)[3] if otros else None
                    break
            if mun:
                break
        if web:
            esquema, resto = web.split("://", 1)
            host, _, camino = resto.partition("/")
            try:
                host = html.unescape(host).lower().encode("idna").decode()
            except UnicodeError:
                web = None
            if web and not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", host):
                web = None
            if web:
                if re.search(r"(?i)botiga|tienda|shop|categor|product|cart|cesta", camino) or host.startswith(("tienda.", "shop.", "botiga.")):
                    camino = ""
                    host = re.sub(r"^(tienda|shop|botiga)\.", "www.", host)
                web = f"{esquema}://{host}/{camino}".rstrip("/") + ("/" if not camino else "")
        cambios[f][i] = (web, mun)
    # una misma web asignada a dos bodegas del mismo sitio no es de ninguna con seguridad: se descarta
    repetidas = collections.Counter((dominio(u), dominio(c[i][0])) for f, i, u in tareas for c in [cambios[f]] if i in c and c[i][0])
    for f, i, u in tareas:
        c = cambios[f]
        if i in c and c[i][0] and repetidas[(dominio(u), dominio(c[i][0]))] > 1:
            c[i] = (None, c[i][1])
    n_web = n_mun = 0
    por_sitio = collections.Counter()
    for f, c in cambios.items():
        bs = json.loads(Path(f).read_text(encoding="utf-8"))
        for b in bs:
            if b["id"] in c:
                web, mun = c[b["id"]]
                if web and not b.get("web"):
                    b["web"] = web
                    n_web += 1
                    por_sitio[dominio(next(x["url"] for x in b["fuentes"]))] += 1
                if mun and not b.get("municipio"):
                    b["municipio"] = mun
                    n_mun += 1
        Path(f).write_text(json.dumps(bs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(paginas)} fichas leídas: {n_web} webs y {n_mun} municipios completados")
    print(dict(por_sitio.most_common()))


PROVINCIA_CP = {"Araba/Álava": "01", "Álava": "01", "Albacete": "02", "Alicante": "03", "Almería": "04", "Ávila": "05", "Badajoz": "06", "Illes Balears": "07", "Barcelona": "08", "Burgos": "09", "Cáceres": "10",
                "Cádiz": "11", "Castellón": "12", "Ciudad Real": "13", "Córdoba": "14", "A Coruña": "15", "Cuenca": "16", "Girona": "17", "Granada": "18", "Guadalajara": "19", "Gipuzkoa": "20", "Huelva": "21",
                "Huesca": "22", "Jaén": "23", "León": "24", "Lleida": "25", "La Rioja": "26", "Lugo": "27", "Madrid": "28", "Málaga": "29", "Murcia": "30", "Navarra": "31", "Ourense": "32", "Asturias": "33",
                "Palencia": "34", "Las Palmas": "35", "Pontevedra": "36", "Salamanca": "37", "Santa Cruz de Tenerife": "38", "Cantabria": "39", "Segovia": "40", "Sevilla": "41", "Soria": "42", "Tarragona": "43",
                "Teruel": "44", "Toledo": "45", "Valencia": "46", "Valladolid": "47", "Bizkaia": "48", "Zamora": "49", "Zaragoza": "50"}


def sin_municipio_con_web():
    for f in sorted(glob.glob("data/bodegas/*.json")):
        for b in json.loads(Path(f).read_text(encoding="utf-8")):
            if b.get("web") and not b.get("municipio"):
                yield f, b


def descargar_webs(carpeta):
    """Portada (y página de contacto, si la enlaza) de la web propia de las bodegas que no tienen municipio."""
    def una(t):
        _, b = t
        r = Path(carpeta) / "_propias" / (b["id"] + ".html")
        if r.exists():
            return 0
        r.parent.mkdir(parents=True, exist_ok=True)
        pide = lambda u: subprocess.run(["curl", "-sS", "-L", "-m", "30", "-A", AGENTE, u], capture_output=True, text=True, errors="replace").stdout
        s = pide(b["web"])
        m = re.search(r'href="([^"#]*(contact|kontakt|on-som|donde-estamos|localizacion)[^"#]*)"', s, flags=re.I)
        if m:
            u = m.group(1)
            if not u.startswith("http"):
                u = re.match(r"https?://[^/]+", b["web"]).group(0) + "/" + u.lstrip("/")
            if dominio(u) == dominio(b["web"]):
                time.sleep(1)
                s += "\n" + pide(u)
        r.write_text(s, encoding="utf-8")
        return 1
    with ThreadPoolExecutor(10) as hilos:
        print(sum(hilos.map(una, list(sin_municipio_con_web()))), "webs propias descargadas", flush=True)


def aplicar_webs(carpeta, nombres):
    """Municipio desde la web propia: solo si todas las direcciones con código postal de la provincia de la bodega apuntan al mismo municipio."""
    ine = json.loads(Path(nombres).read_text(encoding="utf-8"))
    por_prov = collections.defaultdict(dict)
    for codigo, nombre in ine.items():
        for variante in re.split(r"\s*/\s*", nombre):
            m = re.match(r"^(.*), (El|La|Los|Las|Els|Les|L'|O|A|Os|As)$", variante)
            if m:
                variante = (m.group(2) + " " + m.group(1)).replace("' ", "'")
            por_prov[codigo[:2]][plano(variante)] = variante
    cambios = collections.defaultdict(dict)
    for f, b in sin_municipio_con_web():
        r = Path(carpeta) / "_propias" / (b["id"] + ".html")
        prov = PROVINCIA_CP.get(b.get("provincia") or "")
        if not r.exists() or not prov:
            continue
        _, lineas = leer(b["web"], r.read_text(encoding="utf-8", errors="replace"))
        hallados = set()
        for l in lineas:
            texto = plano(re.sub(r"\([^)]*\)", " ", l))
            for m in re.finditer(r"\b(%s\d{3})\b" % prov, texto):
                cand = [(x.start(), -len(k), v) for k, v in por_prov[prov].items() if len(k) > 2 and plano(v) not in CAPITALES for x in [re.search(r"\b" + re.escape(k) + r"\b", texto[m.end():m.end() + 60])] if x]
                if cand:
                    hallados.add(min(cand)[2])
        if len(hallados) == 1:
            cambios[f][b["id"]] = hallados.pop()
    n = 0
    for f, c in cambios.items():
        bs = json.loads(Path(f).read_text(encoding="utf-8"))
        for b in bs:
            if b["id"] in c and not b.get("municipio"):
                b["municipio"] = c[b["id"]]
                n += 1
        Path(f).write_text(json.dumps(bs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{n} municipios completados desde la web propia de la bodega")
    return cambios


if __name__ == "__main__":
    {"descargar": descargar, "aplicar": aplicar, "descargar-webs": descargar_webs, "aplicar-webs": aplicar_webs}[sys.argv[1]](*sys.argv[2:])
