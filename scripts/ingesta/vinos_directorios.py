"""Vinos (y algún dato más de la bodega) que los Consejos publican en la ficha de cada bodega de su directorio.

Uso: python3 -I scripts/ingesta/vinos_directorios.py <carpeta> [--fecha AAAA-MM-DD]
  <carpeta>/pags.json, b/*.html   ← fichas de bodega ya usadas por directorios_web.py (Costers del Segre y Abona)
  <carpeta>/vins.json, v/*.html   ← {url de bodega: [/vins/<vino>, …]} y la ficha de cada vino en costersdelsegre.es
  <carpeta>/l/tacoronte.html      ← http://tacovin.com/vinos/bodegas/

Qué se toma: nombre del vino, tipo, uvas (solo Costers las da) y, de la bodega, localidad, web, año de fundación y si recibe visitas.
Qué no: notas de cata, textos descriptivos, teléfonos, correos ni personas de contacto.
Abona y Tacoronte dan «Marca: blanco seco · tinto joven»: cada combinación de marca y tipo se guarda como un vino y la fuente lo dice.
"""
import datetime, hashlib, html, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from mapa import slug
from directorios_web import nombre_de, lineas_con_enlaces, PERSONAS

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
UVAS = {"ull de llebre": "tempranillo", "macabeu": "macabeo", "chardonay": "chardonnay", "garnatxa negra": "garnacha-tinta", "garnatxa blanca": "garnacha-blanca",
        "garnacha blanca": "garnacha-blanca", "garnatxa tintorera": "garnacha-tintorera", "albarinyo": "albarino", "mazuela o samsó": "mazuela", "xarel·lo": "xarello",
        "marcelan": "marselan", "chenin": "agudelo", "monastrell o garrut": "monastrell"}
TIPO_CAT = {"negre": "tinto", "blanc": "blanco", "white": "blanco", "blanco": "blanco", "rosat": "rosado", "rosado": "rosado", "escumós": "espumoso"}


def lineas(ruta):
    return [l for l in lineas_con_enlaces(ruta) if not l.startswith("[[")]


def tipo_de(texto):
    t = texto.lower()
    if re.search(r"espumoso", t):
        return "espumoso"
    if re.search(r"\bdulce\b|naturalmente dulce", t):
        return "dulce"
    for k, v in (("tinto", "tinto"), ("rosado", "rosado"), ("blanco", "blanco"), ("malvas[ií]a", "blanco")):
        if re.search(k, t):
            return v
    return None


def crianza_de(texto):
    t = texto.lower()
    return "crianza" if re.search(r"c(r)?ianza", t) else "otra" if re.search(r"barrica|madera|roble", t) else "sin-mencion"


def vino(bodega, zona, nombre, tipo, crianza, url, que, uvas=()):
    return {"id": f"{bodega}--{slug(nombre)}"[:120].rstrip("-"), "bodega": bodega, "nombre": nombre, "zona": zona, "figura": "DO", "tipo": tipo, "crianza": crianza,
            "variedades": [{"variedad": u} for u in uvas], "premios": [], "puntuaciones": [], "verificado": True, "fuentes": [{"url": url, "fecha": FECHA, "que": que}]}


def expandir(pares):
    """[(marca, 'blanco joven seco · tinto joven')] → [(nombre del vino, tipo, crianza)]"""
    out = []
    for marca, lista in pares:
        for t in re.split(r"\s*·\s*|\s*,\s+|\s+y\s+(?=[Tt]into|[Bb]lanco|[Rr]osado)", lista.strip(" .:")):
            t = t.strip(" .:")
            tipo = tipo_de(t) or tipo_de(marca)
            t = re.sub(r"(?i)^vino ", "", t)
            if not t or not tipo or len(t) > 45:
                continue
            nombre = t if marca.lower() in t.lower() or not marca else f"{c.capital(marca) if marca.isupper() else marca} {t[0].lower() + t[1:] if t[:2].istitle() and not t.isupper() else t}"
            if marca and marca.lower() not in t.lower():  # «Marba tinto Barrica» → «Marba tinto barrica»
                nombre = re.sub(r"\b(Tinto|Blanco|Rosado|Seco|Afrutado|Barrica|Crianza|Dulce|Maceración Carbónica|Selección|Joven|Semiseco|Madera)\b", lambda m: m.group(0).lower(), nombre)
            out.append((re.sub(r"\s+", " ", nombre), tipo, crianza_de(t)))
    return list(dict.fromkeys(out))


def cargar(fichero):
    return json.loads((Path("data/bodegas") / fichero).read_text(encoding="utf-8"))


def guardar(fichero, lista):
    (Path("data/bodegas") / fichero).write_text(json.dumps(lista, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def anotar(b, url, que):
    b["fuentes"] = [f for f in b["fuentes"] if not (f["url"] == url and f["que"] == que)] + [{"url": url, "fecha": FECHA, "que": que}]


def costers(carpeta):
    pags = json.loads((carpeta / "pags.json").read_text(encoding="utf-8"))["costers"]
    vins = json.loads((carpeta / "vins.json").read_text(encoding="utf-8"))
    lista = cargar("cataluna.json")
    por_fuente = {f["url"]: b for b in lista if "costers-del-segre" in b["zonas"] for f in b["fuentes"]}
    vinos, sin_uva = [], set()
    for url, f in pags:
        b = por_fuente.get(url)
        if not b:
            continue
        L = lineas(carpeta / f)
        d = next((x for x in L[:8] if re.search(r"\b25\d{3} - \(Lleida\)", x)), None)
        if d and not b.get("municipio"):
            b["municipio"] = re.search(r"([^,]+),\s*25\d{3} - ", d).group(1).strip()
        w = next((x for x in L[:8] if re.match(r"^www\.[\w.\-]+\.\w+$", x)), None)
        if w and not b.get("web"):
            b["web"] = c.web("https://" + w)
        if d or w:
            anotar(b, url, "ficha de la bodega en el directorio del Consejo: localidad y web")
        for h in vins.get(url, []):
            X = lineas(carpeta / "v" / (hashlib.sha1(h.encode()).hexdigest()[:12] + ".html"))
            i = next((n for n, x in enumerate(X) if re.search(r"\d{5} - \(", x)), None)
            if i is None or X[i + 1].lower() not in TIPO_CAT:
                continue
            uvas, j = [], i + 2
            while j < len(X) - 1 and (X[j] == "|" or X[j + 1] == "|"):
                if X[j] != "|":
                    u = re.sub(r"\s+", " ", X[j]).lower()
                    u = UVAS.get(u, slug(u))
                    uvas.append(u) if u in VARIEDADES else sin_uva.add(X[j])
                j += 1
            nombre = X[2] if X[2] != "Skip to main content" else X[1].split(" | ")[0]
            nombre = c.capital(nombre) if nombre.isupper() else nombre
            vinos.append(vino(b["id"], "costers-del-segre", nombre, TIPO_CAT[X[i + 1].lower()], "sin-mencion", "https://www.costersdelsegre.es" + h,
                              "ficha de vino del Consejo Regulador: tipo y variedades", list(dict.fromkeys(uvas))))
    guardar("cataluna.json", lista)
    if sin_uva:
        print("  uvas sin identificar:", sorted(sin_uva))
    return vinos


MUNI_ABONA = {"San Miguel": "San Miguel de Abona", "Granadilla": "Granadilla de Abona"}


def abona(carpeta):
    pags = json.loads((carpeta / "pags.json").read_text(encoding="utf-8"))["abona"]
    lista = cargar("canarias.json")
    por_fuente = {f["url"]: b for b in lista if "abona" in b["zonas"] for f in b["fuentes"]}
    vinos = []
    for url, f in pags:
        b = por_fuente.get(url)
        if not b:
            continue
        L = lineas(carpeta / f)
        d = next((x for x in L if re.search(r"^(C/|Ctra|Camino|Avda|Calle|Lomo)", x)), None)
        if d and not b.get("municipio") and not re.search(r"\d{5}", d):
            m = d.rstrip(". ").rsplit(". ", 1)[-1].strip()
            if m and not re.search(r"\d", m) and len(m) < 25 and m != "Santa Cruz de Tenerife":
                b["municipio"] = MUNI_ABONA.get(m, m)
        a = next((re.sub(r"\D", "", x) for x in L if x.startswith("Año de fundación")), None)
        if a and 1800 < int(a) < 2030:
            b["fundacion"] = int(a)
        v = next((x for x in L if x.startswith("Visita a bodega:")), None)
        if v:
            b["visitas"] = v.split(":", 1)[1].strip().lower().startswith("s")
        anotar(b, url, "ficha de la bodega en el directorio del Consejo: localidad, año de fundación, visitas y vinos")
        if "VINOS" in L:
            i = L.index("VINOS")
            blo = L[i + 1: L.index("SERVICIOS") if "SERVICIOS" in L else i + 8]
            pares, k = [], 0
            while k < len(blo) - 1:  # «MARCA:» y, en la línea siguiente, sus tipos (los dos puntos pueden ir en cualquiera de las dos)
                cab, cuerpo = blo[k].strip(), blo[k + 1].strip()
                if cab.endswith(":") or cuerpo.startswith(":"):
                    marca = cab.strip(" :")
                    pares.append(("" if re.match(r"(?i)^vinos? (blancos?|tintos?|rosados?)$", marca) else marca, cuerpo if not re.match(r"(?i)^vinos? ", marca) else cuerpo))
                    if re.match(r"(?i)^vinos? (blancos?|tintos?|rosados?)$", marca):  # «Vinos blancos: A, B»: el tipo lo da la cabecera
                        tipo = tipo_de(marca)
                        pares.pop()
                        for n in re.split(r"\s*,\s+", cuerpo.strip(" .:")):
                            if n and len(n) < 60:
                                vinos.append(vino(b["id"], "abona", n[0].upper() + n[1:], tipo_de(n) if tipo_de(n) == "dulce" else tipo, crianza_de(n), url, "vinos de la bodega según el directorio del Consejo Regulador"))
                    k += 2
                else:
                    k += 1
            for nombre, tipo, crianza in expandir(pares):
                vinos.append(vino(b["id"], "abona", nombre, tipo, crianza, url, "marca y tipo de vino según el directorio del Consejo Regulador; el nombre une la marca con el tipo"))
    guardar("canarias.json", lista)
    return vinos


def tacoronte(carpeta):
    url = "http://tacovin.com/vinos/bodegas/"
    lista = cargar("canarias.json")
    por_nombre = {c.limpio(b["nombre"]).lower(): b for b in lista if "tacoronte-acentejo" in b["zonas"]}
    L, vinos = lineas(carpeta / "l" / "tacoronte.html"), []
    for i, l in enumerate(L):
        if l != "MARCA":
            continue
        nombre = c.nombre_y_razon(c.capital(L[i - 1]))[0]
        b = por_nombre.get(nombre.lower()) or por_nombre.get(f"bodega {nombre}".lower())
        if not b:
            continue
        marcas = L[i + 1: next(k for k in range(i + 1, i + 30) if L[k] == "CONTACTO")]
        # «Tinto», «Blanco Seco»… sin marca: son los vinos que la bodega vende con su propio nombre
        generico = r"(?i)^(tinto|blanco|rosado|seco|afrutado|barrica|crianza|dulce|maceraci[oó]n carb[oó]nica|selecci[oó]n|joven|semiseco|y|\s)+$"
        propia = re.sub(r"^Bodegas? ", "", b["nombre"])
        pares = []
        for x in marcas:
            x = re.sub(r"(?i)^marca:?\s+", "", x)
            if ":" in x:
                pares.append(tuple(x.split(":", 1)))
            else:
                pares.append((propia, x) if re.match(generico, x) else ("", x))
        for n, tipo, crianza in expandir(pares):
            vinos.append(vino(b["id"], "tacoronte-acentejo", n, tipo, crianza, url, "marcas de la bodega según el directorio del Consejo Regulador" + ("" if n in marcas else "; el nombre une la marca con el tipo")))
    return vinos


if __name__ == "__main__":
    carpeta = Path(sys.argv[1])
    VARIEDADES = {v["id"] for v in json.loads(Path("data/variedades.json").read_text(encoding="utf-8"))}
    for zona, fn in (("costers-del-segre", costers), ("abona", abona), ("tacoronte-acentejo", tacoronte)):
        vs = list({v["id"]: v for v in fn(carpeta)}.values())
        Path(f"data/vinos/{zona}.json").write_text(json.dumps(vs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{zona}.json: {len(vs)} vinos de {len({v['bodega'] for v in vs})} bodegas")


# --- Marcas (sin tipo de vino) de Valle de la Orotava y Valle de Güímar: van a `marcas` de la bodega, no a vinos ------------
def _corte(L, desde, hasta):
    if desde not in L:
        return []
    i = L.index(desde)
    j = next((k for k in range(i + 1, len(L)) if L[k] in hasta), min(len(L), i + 8))
    return L[i + 1:j]


def marcas(carpeta):
    pags = json.loads((carpeta / "pags.json").read_text(encoding="utf-8"))
    lista = cargar("canarias.json")
    n = {"orotava": 0, "guimar": 0}
    for corta, zona in (("orotava", "valle-de-la-orotava"), ("guimar", "valle-de-guimar")):
        por_fuente = {f["url"]: b for b in lista if zona in b["zonas"] for f in b["fuentes"]}
        for url, f in pags[corta]:
            b = por_fuente.get(url)
            if not b or not (carpeta / f).exists():
                continue
            L = lineas(carpeta / f)
            if corta == "orotava":
                bruto = " , ".join(_corte(L, "Marcas", ("Vinos", "Nuestros vinos", "Todas las Bodegas")))
                d = _corte(L, "Dirección", ("Contacto", "Marcas"))
                if d and not b.get("municipio"):
                    m = re.split(r"[,.]", re.sub(r"\b38\d{3}\b", "", d[-1]).strip(" .,"))[-1].strip()
                    if m and not re.search(r"\d", m) and len(m) < 30:
                        b["municipio"] = m
            else:
                bruto = " , ".join(_corte(L, "VINOS", ("INFORMACIÓN DE CONTACTO", "SERVICIOS")))
            ms = [c.capital(x.strip(" .")) if x.strip(" .").isupper() else x.strip(" .") for x in re.split(r"\s*,\s*", bruto)]
            # la lista mezcla marcas con tipos («Blanco Seco»): los tipos sueltos no son marcas
            tipo_suelto = r"(?i)^(tinto|blanco|rosado|seco|afrutado|barrica|crianza|dulce|tradicional|espumoso|joven|semiseco|albillo|y|de uva tinta|[\s\-])+$"
            ms = [x for x in dict.fromkeys(ms) if 1 < len(x) < 40 and not re.search(r"@|\d{6}", x) and not re.match(tipo_suelto, x)]
            if ms:
                b["marcas"] = ms[:25]
                anotar(b, url, "ficha de la bodega en el directorio del Consejo: marcas" + (" y localidad" if corta == "orotava" else ""))
                n[corta] += 1
    guardar("canarias.json", lista)
    print("marcas:", n)


if __name__ == "__main__":
    marcas(Path(sys.argv[1]))
