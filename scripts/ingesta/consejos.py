#!/usr/bin/env python3
"""Carga bodegas desde los listados públicos de tres Consejos Reguladores.

Uso:
  python3 scripts/ingesta/consejos.py rueda     rueda.html                 # https://dorueda.com/bodegas/
  python3 scripts/ingesta/consejos.py monterrei monterrei.txt              # pdftotext -layout del listado de inscritas
  python3 scripts/ingesta/consejos.py guadiana  carpeta_con_fichas_html/   # una ficha por bodega de riberadelguadiana.eu/bodegas/
  python3 scripts/ingesta/consejos.py valdeorras valdeorras.txt            # pdftotext -layout del listado de inscritas
  python3 scripts/ingesta/consejos.py ribeiro   carpeta_con_fichas_html/   # una ficha por bodega de ribeiro.wine/es/bodegas-y-colleiteiros/
  python3 scripts/ingesta/consejos.py rias-baixas carpeta_con_fichas_html/ # una ficha por bodega de doriasbaixas.com/bodega/

No se cargan teléfonos, correos ni titulares que son personas físicas.
Lo curado a mano (experiencias, coordenadas, fundación) se conserva al recargar.
"""
import json, re, sys, html, glob, datetime
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug, RAIZ

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
LEGAL = r",?\s+(S\.?\s?L\.?(N\.E\.)?U?\.?|S\.?\s?A\.?[TU]?\.?|S\.?\s?C\.?(G\.)?|S\.\s?Coop\.?(\s?Galega)?|C\.?B\.?)\.?$"
# La dirección postal solo se publica si el titular es una sociedad o una cooperativa: la de un autónomo puede ser su domicilio.
ES_SOCIEDAD = lambda razon, nombre: bool(razon) or bool(re.search(r"cooperativa", nombre, flags=re.I))
CONSERVAR = ("experiencias", "coordenadas", "fundacion", "visitas", "ids_externos", "marcas", "direccion")


def limpio(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def web(u):
    u = u.strip()
    if not u:
        return None
    if not u.startswith("http"):
        u = "https://" + u
    p = urlparse(u.split()[0])
    ok = re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", p.netloc.lower()) and re.fullmatch(r"[\w./%~+-]*", p.path)
    return f"https://{p.netloc.lower()}{p.path if p.path else '/'}" if ok else None


def nombre_y_razon(texto):
    texto = re.sub(r"\s+", " ", texto).strip()
    corto = re.sub(LEGAL, "", texto, flags=re.I).strip(" ,")
    return corto, (texto if corto != texto else None)


def guardar(fichero, bodegas, zonas_prefijo):
    """Sustituye en el fichero las bodegas de estas zonas y deja intactas las de otras."""
    destino = RAIZ / "data/bodegas" / fichero
    previas = json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else []
    viejas = {b["id"]: b for b in previas}
    ajenas = [b for b in previas if not any(z.startswith(zonas_prefijo) for z in b.get("zonas", []))]
    vistos = set(b["id"] for b in ajenas)
    # una bodega que ya tiene ficha en otro fichero (inscrita en dos denominaciones) no se duplica: se le añade la zona
    otras = {}
    for f in sorted((RAIZ / "data/bodegas").glob("*.json")):
        if f.name != fichero:
            otras[f] = json.loads(f.read_text(encoding="utf-8"))
    propias = []
    for b in bodegas:
        casa = next(((f, x) for f, lista in otras.items() for x in lista if x["id"] == b["id"]), None)
        if casa:
            f, x = casa
            x["zonas"] += [z for z in b["zonas"] if z not in x["zonas"]]
            x["fuentes"] += [q for q in b["fuentes"] if q["url"] not in [y["url"] for y in x["fuentes"]]]
            f.write_text(json.dumps(otras[f], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print(f"  {b['id']}: ya tenía ficha en {f.name}; se le añade la zona")
        else:
            propias.append(b)
    bodegas = propias
    for b in bodegas:
        base, n = b["id"], 2
        while b["id"] in vistos:
            b["id"] = f"{base}-{n}"; n += 1
        vistos.add(b["id"])
        v = viejas.get(b["id"])
        if v:
            extra = [z for z in v.get("zonas", []) if not z.startswith(zonas_prefijo) and z not in b["zonas"]]
            if extra:
                b["zonas"] += extra
                b["fuentes"] += [q for q in v.get("fuentes", []) if q["url"] not in [y["url"] for y in b["fuentes"]]]
            for k in CONSERVAR:
                if k in v and k not in b:
                    b[k] = v[k]
            if v.get("detalle") == "completo":
                b["detalle"] = "completo"
    destino.write_text(json.dumps(ajenas + bodegas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{fichero}: {len(bodegas)} bodegas cargadas, {len(ajenas)} de otras zonas sin tocar")


# ---------------------------------------------------------------- Rueda
PROV_RUEDA = {"Nieva": "Segovia", "Santiuste de San Juan Bautista": "Segovia", "Aldeanueva del Codonal": "Segovia"}


def rueda(ruta):
    URL = "https://dorueda.com/bodegas/"
    t = Path(ruta).read_text(encoding="utf-8", errors="ignore")
    bodegas = []
    for fila in re.findall(r"<tr[^>]*>(.*?)</tr>", t, flags=re.S):
        c = {k: v for k, v in re.findall(r'<td class="([a-z_]+)-field">(.*?)</td>', fila, flags=re.S)}
        if "bodega" not in c:
            continue
        municipio = limpio(c["city"])
        nombre, razon = nombre_y_razon(limpio(c["bodega"]))
        con_marca = re.fullmatch(r"(.+?,\s*S\.[AL]\.?U?\.?)\s*\((.+)\)", limpio(c["bodega"]))  # «Sociedad, S.A. (MARCA)»
        if con_marca:
            nombre, razon = capital(con_marca.group(2)), con_marca.group(1)
        coop = re.fullmatch(r"(.+?),\s*Sdad\.\s*Coop\.?", nombre)
        if coop:
            nombre, razon = coop.group(1), nombre
        m = re.search(r'href="([^"]+)"', c.get("website", ""))
        sitio = web(m.group(1)) if m else None
        b = {"id": f"{slug(municipio)}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b.update(zonas=["rueda"], municipio=municipio, provincia=PROV_RUEDA.get(municipio, "Valladolid"), ccaa="Castilla y León")
        if sitio:
            b["web"] = sitio
        exp, visitable = [], limpio(c.get("visitable", ""))
        f = [{"url": URL, "fecha": FECHA}]
        if visitable in ("Sí", "Ruta del Vino de Rueda"):
            exp.append({"tipo": "visita", "detalle": "Bodega visitable" + (", adherida a la Ruta del Vino de Rueda" if visitable != "Sí" else ""), "fuentes": f})
            b["visitas"] = True
        elif visitable == "No":
            b["visitas"] = False
        m = re.search(r'href="([^"]+)"', c.get("url_tienda_on_line", ""))
        if m and sitio:
            dominio = lambda u: ".".join(urlparse(u).netloc.lower().split(".")[-2:])
            if dominio(m.group(1)) == dominio(sitio):  # solo la tienda propia; las de terceros no son una experiencia de la bodega
                exp.append({"tipo": "tienda", "detalle": "Tienda en línea propia", "reserva_url": html.unescape(m.group(1)), "fuentes": f})
        if exp:
            b["experiencias"] = exp
        b.update(detalle="basico", verificado=True, fuentes=[{"url": URL, "fecha": FECHA, "que": "listado de bodegas del Consejo Regulador"}])
        bodegas.append(b)
    guardar("castilla-y-leon.json", bodegas, "rueda")


# ---------------------------------------------------------------- Monterrei
MUNICIPIOS_MONTERREI = ["Castrelo do Val", "Monterrei", "Oímbra", "Oimbra", "Verín", "Toén", "Riós", "Vilardevós", "Cualedro", "Laza"]


def monterrei(ruta):
    URL = "https://www.domonterrei.wine/wp-content/uploads/2026/11/Listado_inscritas_29-10-2026_CRDO-MONTERREI.pdf"
    lineas = Path(ruta).read_text(encoding="utf-8").splitlines()
    bodegas, omitidas, sueltas = [], [], []
    for i, l in enumerate(lineas):
        m = re.match(r"^\s*(\d+)\s{2,}(.+?)\s{2,}(?:(.+?)\s{2,})?[\d ]{9,}\s*$", l)
        if not m:
            continue
        nombre_txt, direccion = m.group(2).strip(), (m.group(3) or "").strip()
        if not direccion:  # la dirección va partida en la línea anterior (se toma la primera)
            direccion = lineas[i - 1].strip()
        nombre, razon = nombre_y_razon(nombre_txt)
        if razon is None:  # sin forma societaria: es una persona física
            omitidas.append(m.group(1))
            continue
        municipio = next((x for x in MUNICIPIOS_MONTERREI if slug(direccion).endswith(slug(x))), None)
        if municipio is None:
            sueltas.append(nombre)
            continue
        municipio = "Oímbra" if municipio == "Oimbra" else municipio
        bodegas.append({"id": f"{slug(municipio)}-{slug(nombre)}", "nombre": nombre, "razon_social": razon, "zonas": ["monterrei"],
                        "direccion": re.sub(r"\s+", " ", direccion), "municipio": municipio, "provincia": "Ourense", "ccaa": "Galicia",
                        "detalle": "basico", "verificado": True,
                        "fuentes": [{"url": URL, "fecha": FECHA, "que": "registro de bodegas inscritas a 29 de octubre de 2026"}]})
    guardar("galicia.json", bodegas, "monterrei")
    print(f"  personas físicas no cargadas: {len(omitidas)} (n.º {', '.join(omitidas)}); sin municipio reconocido: {sueltas}")


# ---------------------------------------------------------------- Ribera del Guadiana
CP_MUNICIPIO = {"10136": ("Cañamero", "Cáceres"), "06800": ("Mérida", "Badajoz"), "06170": ("La Albuera", "Badajoz"), "06207": ("Aceuchal", "Badajoz")}
# Fichas sin dirección en la web del Consejo: municipio puesto a mano y marcado como no verificado.
SIN_DIRECCION = {"bodegas-santa-marta": ("Santa Marta de los Barros", "Badajoz"), "cave-san-jose": ("Villafranca de los Barros", "Badajoz")}
TIPOS = {"tinto": "tinto", "blanco": "blanco", "rosado": "rosado", "espumoso": "espumoso"}
CRIANZAS = [("gran reserva", "gran-reserva"), ("reserva", "reserva"), ("crianza", "crianza"), ("roble", "roble"), ("joven", "joven"),
            ("fermentado en barrica", "otra"), ("vino de guarda", "otra")]
SUBZONAS = ["tierra-de-barros", "matanegra", "ribera-alta", "ribera-baja", "montanchez"]


def guadiana(carpeta):
    BASE = "https://riberadelguadiana.eu/bodegas/"
    bodegas, vinos = [], []
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        ficha = Path(f).stem
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        nombre, razon = nombre_y_razon(limpio(re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S).group(1)))
        if nombre.isupper():
            nombre = nombre.title()
        cuerpo = re.sub(r"<(script|style|noscript|svg|header|nav|footer)\b.*?</\1>", " ", t, flags=re.S)
        L = [x for x in (re.sub(r"\s+", " ", l).strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", cuerpo)).split("\n")) if x]
        direccion = next((l for l in L if re.search(r"\b(06|10)\d{3}\b", l)), None)
        verificado = True
        if direccion:
            cp = re.search(r"\b((?:06|10)\d{3})\b", direccion).group(1)
            resto = direccion.split(cp, 1)[1].strip(" ,.")
            m = re.match(r"^([A-Za-zÁÉÍÓÚÑáéíóúñ ]+?)(?:\s*[,(].*)?$", resto)
            cand = m.group(1).strip() if m else ""
            if cp in CP_MUNICIPIO and (not cand or cand.lower() in ("badajoz", "cáceres")):
                municipio, provincia = CP_MUNICIPIO[cp]
            else:
                municipio, provincia = cand.title().replace(" De ", " de ").replace(" Del ", " del ").replace(" Los ", " los "), ("Cáceres" if cp.startswith("10") else "Badajoz")
        else:
            (municipio, provincia), verificado = SIN_DIRECCION[ficha], False
        sub = next((s for s in SUBZONAS if re.search(rf"subzonas?[-_]{s}\b", t)), "canamero")
        zona = f"ribera-del-guadiana--{sub}"
        enlaces = [u for u, txt in re.findall(r'<a [^>]*href="(https?://[^"]+)"[^>]*>(.*?)</a>', cuerpo, flags=re.S)
                   if limpio(txt).lower().startswith("www.") and "riberadelguadiana" not in u]
        b = {"id": f"{slug(municipio)}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = [zona]
        if direccion:
            b["direccion"] = direccion
        b.update(municipio=municipio, provincia=provincia, ccaa="Extremadura")
        if enlaces and web(enlaces[0]):
            b["web"] = web(enlaces[0])
        fuente = [{"url": BASE + ficha + "/", "fecha": FECHA, "que": "ficha de bodega certificada del Consejo Regulador"}]
        i = L.index("Vinos de la Bodega") if "Vinos de la Bodega" in L else None
        seg = [l for l in L[i + 1:] if l not in ("VER PRODUCTO", "Scroll al inicio")] if i is not None else []
        urls = re.findall(r'href="(https://riberadelguadiana\.eu/vinos/[^"]+)"', t)
        urls = list(dict.fromkeys(urls))
        pares = list(zip(seg[0::2], seg[1::2]))
        b.update(detalle="medio" if pares else "basico", verificado=verificado, fuentes=fuente)
        bodegas.append(b)
        for n, (vnombre, etiqueta) in enumerate(pares):
            e = etiqueta.lower()
            tipo = next((v for k, v in TIPOS.items() if e.startswith(k)), None)
            if tipo is None:
                print("  etiqueta de vino no reconocida:", etiqueta); continue
            crianza = next((v for k, v in CRIANZAS if k in e), "sin-dato")
            vinos.append({"id": f"{b['id']}--{slug(vnombre)}", "bodega": b["id"], "nombre": vnombre, "zona": zona, "figura": "DO", "tipo": tipo,
                          "crianza": crianza, "variedades": [], "premios": [], "puntuaciones": [], "verificado": True,
                          "fuentes": [{"url": urls[n] if n < len(urls) else BASE + ficha + "/", "fecha": FECHA, "que": f"vino certificado: {etiqueta}"}]})
    guardar("extremadura.json", bodegas, "ribera-del-guadiana")
    ids = {}
    for v in vinos:  # dos vinos con el mismo nombre en una bodega
        ids[v["id"]] = ids.get(v["id"], 0) + 1
        if ids[v["id"]] > 1:
            v["id"] += f"-{ids[v['id']]}"
    validos = {b["id"] for b in json.loads((RAIZ / "data/bodegas/extremadura.json").read_text(encoding="utf-8"))}
    vinos = [v for v in vinos if v["bodega"] in validos]
    (RAIZ / "data/vinos/ribera-del-guadiana.json").write_text(json.dumps(vinos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"  {len(vinos)} vinos")
    for b in bodegas:
        print(f"  {b['zonas'][0].split('--')[1]:16} | {b['municipio']:26} | {b['nombre']:48} | {b.get('web', '-')}")


# ---------------------------------------------------------------- Valdeorras
# Titulares que el listado da como persona física, sin nombre de bodega.
OMITIR_VALDEORRAS = {33}
CORREGIR = {"Vilamartín de Valeorras": "Vilamartín de Valdeorras", "Vilamartin de Valdeorras": "Vilamartín de Valdeorras", "O Barco de V.": "O Barco de Valdeorras", "Petin": "Petín"}
MUNICIPIOS_VALDEORRAS = {"O Barco de Valdeorras", "A Rúa", "Vilamartín de Valdeorras", "O Bolo", "Carballeda de Valdeorras", "Larouco", "Petín", "Rubiá"}


def valdeorras(ruta):
    URL = "https://dovaldeorras.gal/wp-content/uploads/2024/10/Listado-Bodegas-D.O.-Valdeorras-1.pdf"
    lineas = Path(ruta).read_text(encoding="utf-8").splitlines()
    bodegas, omitidas = [], []
    for i, l in enumerate(lineas):
        m = re.match(r"^\s?(\d+)\s(\S.*)$", l)
        if not m:
            continue
        n, partes = int(m.group(1)), re.split(r"\s{2,}", m.group(2).strip())
        direccion = next((x for x in partes[1:] if re.search(r"\b\d{5}\b", x)), None)
        if direccion is None:  # dirección partida entre la línea anterior y la siguiente
            trozos = [x.strip() for x in (lineas[i - 1], lineas[i + 1] if i + 1 < len(lineas) else "") if x.strip() and not re.match(r"^\s?\d+\s\S", x)]
            trozos = [re.split(r"\s{2,}", t)[0] for t in trozos]
            direccion = " ".join(t for t in trozos if not re.match(r"^[\d ]+$", t))
        if n in OMITIR_VALDEORRAS or not re.search(r"\b3\d{4}\b", direccion):
            omitidas.append(str(n))
            continue
        nombre, razon = nombre_y_razon(partes[0])
        cp = re.search(r"\b(3\d{4})\b", direccion).group(1)
        municipio = re.sub(r"\s*\(.*$", "", direccion.split(cp, 1)[1]).strip(" -")
        municipio = municipio.split(" - ")[-1].strip()
        municipio = CORREGIR.get(municipio, municipio)
        if municipio not in MUNICIPIOS_VALDEORRAS:  # el listado da una oficina fuera de la zona
            omitidas.append(str(n))
            continue
        sitio = next((web(x) for x in partes if x.lower().startswith("www.")), None)
        b = {"id": f"{slug(municipio)}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = ["valdeorras"]
        if ES_SOCIEDAD(razon, nombre):
            b["direccion"] = re.sub(r"\s+", " ", direccion)
        b.update(municipio=municipio, provincia="Ourense", ccaa="Galicia")
        if sitio:
            b["web"] = sitio
        b.update(detalle="basico", verificado=True, fuentes=[{"url": URL, "fecha": FECHA, "que": "listado de bodegas inscritas del Consello Regulador"}])
        bodegas.append(b)
    guardar("galicia.json", bodegas, "valdeorras")
    print(f"  no cargadas: n.º {', '.join(omitidas) or 'ninguna'}")
    for b in bodegas:
        print(f"  {b['municipio']:28} | {b['nombre']:40} | {b.get('web', '-')}")


# ---------------------------------------------------------------- Ribeiro
def campo(L, etiqueta):
    return next((l.split(":", 1)[1].strip() for l in L if l.startswith(etiqueta + ":")), None)


def lineas_de(t):
    cuerpo = re.sub(r"<(script|style|noscript|svg|header|nav|footer)\b.*?</\1>", " ", t, flags=re.S)
    cuerpo = re.sub(r"<(h[1-6]|p|li|div|br|tr|td|span)[^>]*>", "\n", cuerpo)
    return [x for x in (re.sub(r"\s+", " ", l).strip() for l in html.unescape(re.sub(r"<[^>]+>", " ", cuerpo)).split("\n")) if x]


MUNICIPIOS_RIBEIRO = ["Ribadavia", "Arnoia", "Castrelo de Miño", "Carballeda de Avia", "Leiro", "Cenlle", "Beade", "Punxín", "Cortegada", "Boborás", "San Amaro", "O Carballiño", "Ourense", "Toén"]


def ribeiro(carpeta):
    BASE = "https://www.ribeiro.wine/es/bodegas-y-colleiteiros/"
    bodegas, sin = [], []
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        L = lineas_de(t)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
        nombre = limpio(h1.group(1)) if h1 else None
        ayto = campo(L, "Ayuntamiento")
        if not nombre or not ayto:
            sin.append(Path(f).stem); continue
        nombre, _ = nombre_y_razon(nombre)
        m = re.match(r"^(\d{5})?\s*(.+)$", ayto)
        cp, municipio = m.group(1), m.group(2).strip(" -")
        municipio = next((x for x in MUNICIPIOS_RIBEIRO if slug(x) == slug(municipio)), None)
        razon = campo(L, "Razón Social")
        # la razón social solo se guarda si es una sociedad; el nombre de una persona física no se carga
        razon = razon if razon and re.search(LEGAL, " " + razon, flags=re.I) else None
        calle = campo(L, "Dirección")
        w = re.search(r'Web:\s*</[^>]+>\s*<a [^>]*href="([^"]+)"|Web:\s*<a [^>]*href="([^"]+)"', t)
        sitio = web((w.group(1) or w.group(2))) if w else None
        c = re.search(r"maps/dir/My\+Location/(-?\d+\.\d+),(-?\d+\.\d+)", t)
        b = {"id": f"{slug(municipio or 'ribeiro')}-{slug(nombre)}", "nombre": nombre}
        if razon and razon != nombre:
            b["razon_social"] = razon
        b["zonas"] = ["ribeiro"]
        if calle and cp and municipio and ES_SOCIEDAD(razon, nombre):
            b["direccion"] = f"{calle}, {cp} {municipio}"
        if municipio:
            b["municipio"] = municipio
        b.update(provincia="Pontevedra" if (cp or "32").startswith("36") else "Ourense", ccaa="Galicia")
        if c and ES_SOCIEDAD(razon, nombre) and 41.5 < float(c.group(1)) < 43.9 and -9.4 < float(c.group(2)) < -6.5:
            b["coordenadas"] = [round(float(c.group(2)), 5), round(float(c.group(1)), 5)]
        if sitio:
            b["web"] = sitio
        b.update(detalle="basico", verificado=True, fuentes=[{"url": BASE + Path(f).stem, "fecha": FECHA, "que": "ficha de bodega del Consello Regulador"}])
        bodegas.append(b)
    guardar("galicia.json", bodegas, "ribeiro")
    print(f"  fichas sin datos suficientes: {sin}")
    print(f"  con coordenadas: {sum(1 for b in bodegas if 'coordenadas' in b)}, con web: {sum(1 for b in bodegas if 'web' in b)}, con dirección: {sum(1 for b in bodegas if 'direccion' in b)}")


# ---------------------------------------------------------------- Rías Baixas
PALABRA_BODEGA = r"\b(adegas?|bodegas?|pazo|viñas?|vi[ñn]os|quinta|lagar|señor[ií]o|cooperativa|terras?|eidos|casa|finca|granxa|vitivin[ií]cola|wines?|cellers?)\b"
MUNICIPIOS_RIAS = ["Cambados", "Meaño", "Sanxenxo", "Ribadumia", "Meis", "Vilanova de Arousa", "Portas", "Caldas de Reis", "Vilagarcía de Arousa", "Barro", "O Grove", "A Illa de Arousa", "Pontevedra", "Poio", "Tui", "Tomiño", "O Rosal", "A Guarda", "Gondomar", "Salvaterra de Miño", "As Neves", "Arbo", "Crecente", "Salceda de Caselas", "A Cañiza", "Ponteareas", "Mondariz", "Soutomaior", "Vedra", "Padrón", "Teo", "Boqueixón", "Touro", "A Estrada", "Silleda", "Vila de Cruces", "Redondela", "Pazos de Borbén"]
SUB_RIAS = {"Val do Salnés": "val-do-salnes", "Condado do Tea": "condado-do-tea", "O Rosal": "o-rosal", "Soutomaior": "soutomaior", "Ribeira do Ulla": "ribeira-do-ulla"}


def rias_baixas(carpeta):
    BASE = "https://doriasbaixas.com/bodega/"
    bodegas, sin, subs = [], [], {}
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        L = lineas_de(t)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
        if not h1 or "DIRECCIÓN" not in L:
            sin.append(Path(f).stem); continue
        nombre_txt = limpio(h1.group(1))
        direccion = L[L.index("DIRECCIÓN") + 1]
        nombre, razon = nombre_y_razon(nombre_txt)
        if razon is None and not re.search(PALABRA_BODEGA, nombre, flags=re.I):
            sin.append(Path(f).stem + " (titular persona física)"); continue
        if nombre.isupper():
            nombre = " ".join(p.capitalize() if p.lower() not in ("de", "do", "da", "dos", "das", "e", "y", "del") else p.lower() for p in nombre.split())
        # el municipio solo se guarda si la dirección nombra uno de los de la denominación; las parroquias no se convierten
        sin_provincia = re.sub(r"[\s,.-]*\(?\b(Pontevedra|A Coruña)\)?\s*$", "", direccion)  # el final "(Pontevedra)" es la provincia, no el municipio
        llano = " " + slug(sin_provincia).replace("-", " ") + " "
        municipio = next((x for x in sorted(MUNICIPIOS_RIAS, key=len, reverse=True) if " " + slug(x).replace("-", " ") + " " in llano), None)
        cpm = re.search(r"(?<!\d)(36\d{3}|15\d{3})(?!\d)", direccion)
        cp = cpm.group(1) if cpm else "36000"
        sub = next((v for k, v in SUB_RIAS.items() if k in L[:12]), None)
        marcas = []
        if "MARCAS" in L:
            marcas = [x.strip(" .") for x in re.split(r",(?![^(]*\))", L[L.index("MARCAS") + 1]) if x.strip(" .")]
        sitio = web(L[L.index("WEB") + 1]) if "WEB" in L and "." in L[L.index("WEB") + 1] else None
        b = {"id": f"{slug(municipio or 'rias-baixas')}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = [f"rias-baixas--{sub}" if sub else "rias-baixas"]
        if municipio and cpm and ES_SOCIEDAD(razon, nombre):
            b["direccion"] = direccion
        if municipio:
            b["municipio"] = municipio
        b.update(provincia="A Coruña" if (sub == "ribeira-do-ulla" and (cp.startswith("15") or municipio in ("Vedra", "Padrón", "Teo", "Boqueixón", "Touro"))) else "Pontevedra", ccaa="Galicia")
        if sitio:
            b["web"] = sitio
        if marcas:
            b["marcas"] = marcas
        if sub:
            subs[b["id"]] = sub
        b.update(detalle="basico", verificado=True, fuentes=[{"url": BASE + Path(f).stem + "/", "fecha": FECHA, "que": "ficha de bodega del Consello Regulador" + (f"; subzona {next(k for k, v in SUB_RIAS.items() if v == sub)}" if sub else "")}])
        bodegas.append(b)
    guardar("galicia.json", bodegas, "rias-baixas")
    import collections
    print(f"  no cargadas: {len(sin)} {sin[:12]}")
    print(f"  por subzona: {dict(collections.Counter(subs.values()))}; con marcas: {sum(1 for b in bodegas if 'marcas' in b)}; con web: {sum(1 for b in bodegas if 'web' in b)}")
    print(f"  sin municipio reconocido: {sum(1 for b in bodegas if 'municipio' not in b)}")


# ---------------------------------------------------------------- Ribeira Sacra
SUB_SACRA = {"amandi": "Amandi", "chantada": "Chantada", "quiroga-bibei": "Quiroga-Bibei", "ribeiras-minho": "Ribeiras do Miño", "ribeiras-sil": "Ribeiras do Sil"}


def texto_plano(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>|<!--.*?-->", "", t, flags=re.S)
    return [x for x in (re.sub(r"[\s\xa0]+", " ", l).strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", t)).split("\n")) if x]


def ribeira_sacra(carpeta):
    """carpeta/listas/<subzona>.html (páginas de subzona) y carpeta/f/<subzona>-<n>.html (fichas)."""
    carpeta = Path(carpeta)
    bodegas, sin, cuenta = [], [], {}
    # listado descargable del Consello (bodegas_csv.php): coordenadas, web y marcas
    oficial, URL_CSV = {}, "https://ribeirasacra.org/bodegas_csv.php?idioma=es"
    if (carpeta / "oficial.csv").exists():
        import csv, io
        for r in csv.reader(io.StringIO((carpeta / "oficial.csv").read_text(encoding="utf-8", errors="ignore")), delimiter=";"):
            if len(r) >= 13 and r[1].startswith("Subzona"):
                oficial[re.sub(r"\s+", " ", r[0]).strip()] = r
    for clave, sub in SUB_SACRA.items():
        lista = (carpeta / "listas" / f"{clave}.html").read_text(encoding="utf-8", errors="ignore")
        L = texto_plano(lista)
        L = L[len(L) - L[::-1].index(f"Subzona de {sub}"):]
        marcas_de, bloque = {}, []
        for l in L:
            if l.startswith("Ver m"):
                if bloque:
                    marcas_de[bloque[0]] = [m.strip(" ,") for m in bloque[2:] if m.strip(" ,")]
                bloque = []
            else:
                bloque.append(l)
        for n, titulo in dict(re.findall(r'directorio/es/\d+/(\d+)" title="\+ ([^"]+)"', lista)).items():
            titulo = html.unescape(titulo).strip()
            url = re.search(r'directorio/es/(\d+)/' + n + '"', lista).group(0).rstrip('"')
            nombre, razon = nombre_y_razon(titulo)
            if re.search(r"\bS\.R\.L\.?$", titulo):
                nombre, razon = re.sub(r",?\s*S\.R\.L\.?$", "", titulo), titulo
            sat = re.match(r"S\.A\.T\.\s+(.+?)(\s+\d+\s+XUGA)?$", titulo)
            if sat:
                nombre, razon = sat.group(1), titulo
            # "Apellidos, Nombre" es el titular de un registro, no un nombre comercial: no se carga
            if razon is None and ("," in titulo or not (re.search(PALABRA_BODEGA, nombre, flags=re.I) or len(nombre.split()) <= 2)):
                sin.append(f"{sub}: titular persona física"); continue
            f = carpeta / "f" / f"{clave}-{n}.html"
            t = f.read_text(encoding="utf-8", errors="ignore")
            F = texto_plano(t)
            i = max(k for k, l in enumerate(F[:400]) if l == titulo) if titulo in F else None
            lugar = next((l for l in (F[i + 1:i + 4] if i is not None else []) if re.fullmatch(r"[^()]+ \((Lugo|Ourense)\)", l)), None)
            calle = next((l for l in (F[i + 1:i + 3] if i is not None else []) if "CP:" in l), None)
            b = {"id": None, "nombre": nombre}
            if razon:
                b["razon_social"] = razon
            b["zonas"] = [f"ribeira-sacra--{clave.replace('minho', 'mino')}"]
            municipio = provincia = None
            if lugar:
                municipio, provincia = re.fullmatch(r"(.+) \((Lugo|Ourense)\)", lugar).groups()
                municipio = {"A Teixiera": "A Teixeira"}.get(municipio, municipio)  # errata de la fuente
            b["id"] = f"{slug(municipio or 'ribeira-sacra')}-{slug(nombre)}"
            if calle and municipio and ES_SOCIEDAD(razon, nombre):
                m = re.fullmatch(r"(.*?)\s*CP:\s*(\d{5})", calle)
                if m:
                    b["direccion"] = f"{m.group(1).strip(' ,')}, {m.group(2)} {municipio}"
            if municipio:
                b["municipio"] = municipio
            b.update(provincia=provincia or "Lugo", ccaa="Galicia")
            w = re.search(r'href="(https?://[^"]+)"[^>]*>\s*(?:<[^>]+>\s*)*Web', t)
            sitio = web(w.group(1)) if w else None
            if sitio and "ribeirasacra.org" not in sitio:
                b["web"] = sitio
            if "Admite visitas" in F:
                b["visitas"] = True
            marcas = list(marcas_de.get(titulo) or [])
            o = oficial.get(re.sub(r"\s+", " ", titulo).strip())
            if o:
                for m in re.split(r"\s*,+\s*", o[11]):
                    if m.strip() and slug(m) not in [slug(x) for x in marcas]:
                        marcas.append(m.strip())
                if "web" not in b and web(o[8]):
                    b["web"] = web(o[8])
                try:
                    lat, lon = float(o[3]), float(o[4])
                    if ES_SOCIEDAD(razon, nombre) and 41.8 < lat < 43.2 and -8.3 < lon < -6.7:
                        b["coordenadas"] = [round(lon, 5), round(lat, 5)]
                except ValueError:
                    pass
            if marcas:
                b["marcas"] = marcas
            b.update(detalle="basico", verificado=True, fuentes=[{"url": "https://ribeirasacra.org/" + url, "fecha": FECHA, "que": f"ficha de bodega del Consello Regulador; subzona {sub}"}])
            if o:
                b["fuentes"].append({"url": URL_CSV, "fecha": FECHA, "que": "listado descargable del Consello Regulador: marcas, web y coordenadas"})
            bodegas.append(b)
            cuenta[sub] = cuenta.get(sub, 0) + 1
    guardar("galicia.json", bodegas, "ribeira-sacra")
    print(f"  no cargadas: {len(sin)}; por subzona: {cuenta}")
    print(f"  con municipio: {sum(1 for b in bodegas if 'municipio' in b)}, con web: {sum(1 for b in bodegas if 'web' in b)}, con dirección: {sum(1 for b in bodegas if 'direccion' in b)}, con marcas: {sum(1 for b in bodegas if 'marcas' in b)}, con coordenadas: {sum(1 for b in bodegas if 'coordenadas' in b)}, visitables: {sum(1 for b in bodegas if b.get('visitas'))}")
    for b in bodegas:
        if "razon_social" not in b:
            print("   sin forma jurídica:", b["nombre"])


# ---------------------------------------------------------------- Toro
VALLADOLID_TORO = ("San Román de Hornija", "Villafranca de Duero", "Pedrosa del Rey")
MUNICIPIOS_TORO = ("Argujillo", "La Bóveda de Toro", "Morales de Toro", "El Pego", "Peleagonzalo", "El Piñero", "San Miguel de la Ribera", "Sanzoles", "Toro", "Valdefinjas", "Venialbo", "Villanueva del Puente") + VALLADOLID_TORO


SOLO_PERSONA_TORO = ("Bodega Dalmacio Gallego Gutiérrez",)


def toro(ruta):
    """CSV obtenido con otro asistente de IA, que cita la página del Consejo Regulador. La página es de acceso restringido: sin comprobar."""
    import csv
    bodegas = []
    for r in csv.DictReader(open(ruta, encoding="utf-8")):
        nombre, municipio = r["nombre_comercial"].strip(), r["municipio"].strip()
        if nombre in SOLO_PERSONA_TORO:
            print("  no cargada (nombre y apellidos de una persona, sin forma jurídica):", nombre); continue
        if not nombre or municipio not in MUNICIPIOS_TORO:
            print("  descartada:", nombre, "|", municipio); continue
        b = {"id": f"{slug(municipio)}-{slug(nombre)}", "nombre": nombre}
        if re.search(r"\b(S\.?\s?L|S\.?\s?A|S\.\s?Coop|C\.?B)\b", r["razon_social"]):
            b["razon_social"] = r["razon_social"].strip()
        b.update(zonas=["toro"], municipio=municipio, provincia="Valladolid" if municipio in VALLADOLID_TORO else "Zamora", ccaa="Castilla y León",
                 detalle="basico", verificado=False,
                 fuentes=[{"url": r["url_fuente"], "fecha": r["fecha_consulta"], "que": "transcripción manual de la página oficial tal como aparece indexada en un buscador, no del HTML original; sin comprobar contra la página"}])
        bodegas.append(b)
    guardar("castilla-y-leon.json", bodegas, "toro")


# ---------------------------------------------------------------- Rioja
SUB_RIOJA = {"Rioja Alta": "rioja-alta", "Rioja Alavesa": "rioja-alavesa", "Rioja Oriental": "rioja-oriental"}
CCAA_RIOJA = {"La Rioja": "La Rioja", "Álava": "País Vasco", "Navarra": "Navarra", "Burgos": "Castilla y León"}
CP_RIOJA = {"26": "La Rioja", "01": "Álava", "31": "Navarra", "09": "Burgos"}
EXP_RIOJA = {
    "visita": ("Visitas a bodegas con degustación", "Visitas o actividades de viñedo", "Visitas exclusivas VIP"),
    "cata": ("Catas / Degustaciones de vinos", "Cursos de cata", "Catas / Degustaciones de otros productos"),
    "restaurante": ("Restaurante", "Restaurante abierto al público", "Comidas bajo petición", "Wine bar"),
    "alojamiento": ("Hotel", "Alojamiento en bodega"),
    "tienda": ("Tienda",),
    "eventos": ("Eventos y reuniones de empresa", "Eventos familiares (bodas, bautizos,...)", "Conciertos", "Exposiciones"),
}
MINUSCULAS = ("de", "del", "la", "las", "los", "y", "e", "el", "en")


def titulo_si_mayusculas(n):
    if n.isupper() and len(n) > 4:
        n = " ".join(p.lower() if p.lower() in MINUSCULAS and i else p.capitalize() for i, p in enumerate(n.split()))
    return n


def uri(u):
    u = (u or "").strip()
    return u if re.fullmatch(r"https?://[A-Za-z0-9.-]+\.[a-z]{2,}(/[\w./%~+?=&#-]*)?", u) else None


def rioja(ruta):
    """JSON del directorio de bodegas del Consejo Regulador (variable dcWineryData de riojawine.com/es/bodegas-rioja/)."""
    bodegas, cuenta = [], {}
    for x in json.loads(Path(ruta).read_text(encoding="utf-8")):
        nombre, razon = nombre_y_razon(titulo_si_mayusculas(limpio(x["name"])))
        cp = (x.get("cp") or "").strip().zfill(5) if (x.get("cp") or "").strip().isdigit() else None
        provincia = x.get("province") or CP_RIOJA.get((cp or "")[:2])
        if not nombre or provincia not in CCAA_RIOJA:
            print("  descartada:", x["name"], "|", x.get("province"), cp); continue
        municipio = limpio(x.get("city") or "") or None
        sub = SUB_RIOJA.get(x.get("zone_name"))
        fuente = {"url": x["permalink"], "fecha": FECHA}
        etiquetas = [a for k in ("visit-types", "facilities") for a in x["attributes"].get(k, [])]
        exps = []
        for tipo, claves in EXP_RIOJA.items():
            hay = [e for e in dict.fromkeys(etiquetas) if e in claves]
            if hay:
                e = {"tipo": tipo, "detalle": "; ".join(hay)}
                if tipo == "visita" and uri(x.get("url_visits")):
                    e["reserva_url"] = uri(x["url_visits"])
                e["fuentes"] = [fuente]
                exps.append(e)
        b = {"id": f"{slug(municipio or 'rioja')}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = [f"rioja--{sub}" if sub else "rioja"]
        # dirección y coordenadas: solo sociedades, cooperativas o bodegas que anuncian visitas en el directorio
        publica = ES_SOCIEDAD(razon, nombre) or bool(exps)
        calle = limpio(x.get("address") or "")
        if publica and calle and municipio:
            b["direccion"] = re.sub(r",\s*España$", "", calle)
        if municipio:
            b["municipio"] = municipio
        b.update(provincia=provincia, ccaa=CCAA_RIOJA[provincia])
        try:
            lat, lon = float(x["lat"]), float(x["lng"])
            if publica and 41.8 < lat < 42.8 and -3.3 < lon < -1.5:
                b["coordenadas"] = [round(lon, 5), round(lat, 5)]
        except (TypeError, ValueError):
            pass
        if web(x.get("url") or ""):
            b["web"] = web(x["url"])
        if exps:
            b["visitas"] = any(e["tipo"] == "visita" for e in exps)
            b["experiencias"] = exps
        b.update(detalle="basico", verificado=True, fuentes=[dict(fuente, que="ficha del directorio de bodegas del Consejo Regulador" + (f"; zona {x['zone_name']}" if sub else ""))])
        bodegas.append(b)
        cuenta[x.get("zone_name")] = cuenta.get(x.get("zone_name"), 0) + 1
    guardar("rioja.json", bodegas, "rioja")
    print(f"  por zona: {cuenta}")
    print(f"  con municipio: {sum(1 for b in bodegas if 'municipio' in b)}, con web: {sum(1 for b in bodegas if 'web' in b)}, con dirección: {sum(1 for b in bodegas if 'direccion' in b)}, con coordenadas: {sum(1 for b in bodegas if 'coordenadas' in b)}, con experiencias: {sum(1 for b in bodegas if 'experiencias' in b)}")


# ---------------------------------------------------------------- Ribera del Duero
EXP_RIBERA = {
    "visita": ("Visita guiada",), "cata": ("Sala de catas", "Curso de cata"), "restaurante": ("Alojamiento y restaurante",),
    "alojamiento": ("Alojamiento y restaurante",), "tienda": ("Tienda",), "eventos": ("Celebraciones", "Reuniones", "Conferencias", "Exposiciones"),
}
PROV_RIBERA = ("Burgos", "Valladolid", "Soria", "Segovia")
NO_BODEGA = re.compile(r"^(prueba\d*|my updated title|consejo regulador.*)$", re.I)
NOMBRE_PILA = r"^(basilio|silvia|diego|dionisio|alberto|ver[oó]nica|adela|asunci[oó]n|david|mercedes|alejandro|carlos|jes[uú]s|jorge|jos[eé]|juan|mar[ií]a|rafael|ra[uú]l|antonio|francisco|manuel|pedro|luis|miguel|[aá]ngel|javier|fernando|pablo|ana|carmen)\b"
SOCIEDAD_O_BODEGA = r"\b(S\.?\s?L\.?U?|S\.?\s?A\.?U?|S\.?\s?C\.?L?|S\.?\s?COOP|SDAD|COOP|C\.?B|S\.?A\.?T|SLL)\b\.?|bodega|viñ|vin[oí]|pago|dominio|hacienda|finca|cepa|wine|lagar|celler|cava|viticultor"


def capital(t):
    """Pasa a tipo título un texto en mayúsculas, sin tocar las siglas de la forma jurídica."""
    if not t.isupper():
        return t
    def palabra(p, i):
        if re.fullmatch(r"(S\.?L\.?U?\.?|S\.?A\.?[UT]?\.?|S\.?C\.?L?\.?|C\.?B\.?|SLL|SCEC|S\.?COOP\.?|C-?LM|CLM|AB),?", p):
            return p
        if p.lower() in MINUSCULAS and i:
            return p.lower()
        return re.sub(r"[^\W\d_]+", lambda m: m.group(0).lower() if m.group(0).lower() in MINUSCULAS and m.start() else m.group(0).capitalize(), p)
    return " ".join(palabra(p, i) for i, p in enumerate(t.split()))


def bloque_postal(L, desde, hasta):
    """Devuelve (calle, cp, municipio, provincia) del bloque de líneas que sigue a 'desde'."""
    if desde not in L:
        return None
    i = L.index(desde)
    B = []
    for l in L[i + 1:i + 9]:
        if l in hasta or l.endswith(":"):
            break
        B.append(l)
    k = next((n for n, l in enumerate(B) if re.fullmatch(r"\d{5}", l)), None)
    if k is None or len(B) < k + 3 or B[k + 2] not in PROV_RIBERA:
        return None
    return (" ".join(B[:k]) or None, B[k], capital(B[k + 1]), B[k + 2])


def ribera_del_duero(carpeta):
    BASE = "https://www.riberadelduero.es/bodegas/"
    bodegas, fuera = [], []
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
        titulo = limpio(h1.group(1)).rstrip(". ") if h1 else ""
        if not titulo or NO_BODEGA.match(titulo):
            fuera.append(f"{titulo or Path(f).stem} (no es una bodega)"); continue
        if not re.search(SOCIEDAD_O_BODEGA, titulo, flags=re.I) and re.search(NOMBRE_PILA, titulo, flags=re.I):
            fuera.append("titular persona física"); continue
        nombre, razon = nombre_y_razon(capital(titulo))
        L = texto_plano(t)
        contacto = bloque_postal(L, "Dirección y contacto", ("Marcas", "Datos de la sociedad"))
        social = bloque_postal(L, "Datos de la sociedad", ("Servicios",))
        calle, cp, municipio, provincia = contacto or social or (None, None, None, None)
        marcas = []
        if "Marcas" in L and "Datos de la sociedad" in L:
            marcas = [m for m in L[L.index("Marcas") + 1:L.index("Datos de la sociedad")] if len(m) < 60]
        w = re.search(r"Web:\s*</[^>]+>\s*(?:<[^>]+>\s*)*<a [^>]*href=\"([^\"]+)\"", t)
        sitio = web(w.group(1)) if w else None
        servicios = []
        if "Servicios" in L:
            i = len(L) - 1 - L[::-1].index("Servicios")
            for x in L[i + 1:i + 40]:
                if x.startswith("(Informaci") or x == "Navegación principal":
                    break
                servicios.append(x)
        fuente = {"url": BASE + Path(f).stem, "fecha": FECHA}
        exps = []
        for tipo, claves in EXP_RIBERA.items():
            hay = [x for x in servicios if x in claves]
            if hay:
                exps.append({"tipo": tipo, "detalle": "; ".join(hay) + " (información aportada por la bodega)", "fuentes": [fuente]})
        b = {"id": f"{slug(municipio or 'ribera-del-duero')}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = ["ribera-del-duero"]
        if contacto and calle and (ES_SOCIEDAD(razon, nombre) or exps):
            b["direccion"] = f"{capital(calle)}, {cp} {municipio}"
        if municipio:
            b["municipio"] = municipio
        b.update(provincia=provincia or "Burgos", ccaa="Castilla y León")
        if sitio:
            b["web"] = sitio
        if exps:
            b["visitas"] = any(e["tipo"] == "visita" for e in exps)
            b["experiencias"] = exps
        if marcas:
            b["marcas"] = marcas
        b.update(detalle="basico", verificado=True, fuentes=[dict(fuente, que="ficha de bodega del Consejo Regulador")])
        if not provincia:
            fuera.append(f"{nombre} (sin dirección en la ficha)"); continue
        bodegas.append(b)
    guardar("castilla-y-leon.json", bodegas, "ribera-del-duero")
    import collections
    print(f"  no cargadas: {len(fuera)} {dict(collections.Counter(re.sub(r'^.*\((.*)\)$', r'\1', x) for x in fuera))}")
    print(f"  por provincia: {dict(collections.Counter(b['provincia'] for b in bodegas))}")
    print(f"  con web: {sum(1 for b in bodegas if 'web' in b)}, con dirección: {sum(1 for b in bodegas if 'direccion' in b)}, con marcas: {sum(1 for b in bodegas if 'marcas' in b)}, con experiencias: {sum(1 for b in bodegas if 'experiencias' in b)}")


# ---------------------------------------------------------------- Cava
SUB_CAVA = {"COMTATS DE BARCELONA": "comtats-de-barcelona", "VALLE DEL EBRO": "valle-del-ebro", "VIÑEDOS DE ALMENDRALEJO": "vinedos-de-almendralejo", "ALTOS DE LEVANTE": "altos-de-levante"}
CP_CAVA = {"08": ("Barcelona", "Cataluña"), "43": ("Tarragona", "Cataluña"), "25": ("Lleida", "Cataluña"), "17": ("Girona", "Cataluña"), "50": ("Zaragoza", "Aragón"),
           "46": ("Valencia", "Comunitat Valenciana"), "06": ("Badajoz", "Extremadura"), "26": ("La Rioja", "La Rioja"), "31": ("Navarra", "Navarra"), "01": ("Álava", "País Vasco"), "09": ("Burgos", "Castilla y León")}


def cava(carpeta):
    BASE = "https://www.cava.wine/es/bodegas/"
    bodegas, fuera, cuenta = [], [], {}
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        L = texto_plano(t)
        if "Contacto" not in L or "Las Bodegas de la D.O. Cava" not in L:
            fuera.append(Path(f).stem); continue
        i, j = L.index("Contacto"), L.index("Las Bodegas de la D.O. Cava")
        B = L[i + 1:j]
        cp = next((x for x in B if re.fullmatch(r"\d{5}", x)), None)
        zi = next((n for n, l in enumerate(L[:i]) if l in SUB_CAVA), None)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
        titulo = limpio(h1.group(1)) if h1 else (L[zi + 1] if zi is not None else "")
        if not titulo or not cp or cp[:2] not in CP_CAVA:
            fuera.append(Path(f).stem); continue
        nombre, razon = nombre_y_razon(capital(titulo))
        k = B.index(cp)
        municipio = B[k - 1] if k >= 1 else None
        calle = B[k - 2] if k >= 2 and "@" not in B[k - 2] and not re.match(r"^(www\.|http|\+?\d[\d ]+$)", B[k - 2]) else None
        sitio = next((web(x) for x in B if re.match(r"^(www\.|https?://)", x)), None)
        sub = SUB_CAVA[L[zi]] if zi is not None else None
        provincia, ccaa = CP_CAVA[cp[:2]]
        fuente = {"url": BASE + Path(f).stem + "/", "fecha": FECHA}
        exps = []
        if "Enoturismo" in L[zi or 0:i]:
            exps.append({"tipo": "visita", "detalle": "Enoturismo, según la ficha del Consejo Regulador", "fuentes": [fuente]})
        if "Tienda Online" in L[zi or 0:i]:
            exps.append({"tipo": "tienda", "detalle": "Tienda en línea", "fuentes": [fuente]})
        b = {"id": f"{slug(municipio or 'cava')}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = [f"cava--{sub}" if sub else "cava"]
        if calle and municipio and (ES_SOCIEDAD(razon, nombre) or exps):
            b["direccion"] = f"{calle}, {cp} {municipio}"
        if municipio:
            b["municipio"] = municipio
        b.update(provincia=provincia, ccaa=ccaa)
        if sitio:
            b["web"] = sitio
        if exps:
            b["visitas"] = any(e["tipo"] == "visita" for e in exps)
            b["experiencias"] = exps
        b.update(detalle="basico", verificado=True, fuentes=[dict(fuente, que="ficha de bodega del Consejo Regulador")])
        bodegas.append(b)
        cuenta[sub] = cuenta.get(sub, 0) + 1
    guardar("cava.json", bodegas, "cava")
    print(f"  no cargadas: {fuera}; por zona: {cuenta}")
    print(f"  con web: {sum(1 for b in bodegas if 'web' in b)}, con dirección: {sum(1 for b in bodegas if 'direccion' in b)}, visitables: {sum(1 for b in bodegas if b.get('visitas'))}")


# ---------------------------------------------------------------- La Mancha
def la_mancha(carpeta):
    """Listados en PDF del Consejo Regulador por provincia y registro (elaboradoras, crianza, comercializadoras), pasados a texto con pdftotext -layout."""
    PROV = {"albacete": "Albacete", "real": "Ciudad Real", "cuenca": "Cuenca", "toledo": "Toledo"}
    REG = {"elabor": "elaboradoras", "crianza": "crianza", "comercializ": "comercializadoras"}
    vistas, fuera = {}, 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.txt"))):
        stem = Path(f).stem
        provincia = next(v for k, v in PROV.items() if k in stem.lower())
        registro = next(v for k, v in REG.items() if k in stem.lower())
        url = next(u for u in re.findall(r"https://lamanchawines.com/wp-content/uploads/[^\"]+\.pdf", (Path(carpeta).parent / "mancha.html").read_text(errors="ignore")) if u.endswith("/" + stem + ".pdf"))
        for linea in Path(f).read_text(encoding="utf-8").splitlines():
            c = [x.strip() for x in re.split(r"\s{2,}", linea.strip()) if x.strip()]
            if len(c) < 2 or c[0].startswith("Nombre comercial") or "@" in c[0] or "@" in c[1] or re.fullmatch(r"[\d ]+", c[1]):
                continue
            titulo, poblacion = c[0], c[1]
            poblacion = re.sub(r"^(.*), (La|El|Los|Las)$", r"\2 \1", poblacion)
            titulo = re.sub(r"^(.*?,\s?S\.?[LA]\.?U?\.?)-.*$", r"\1", titulo).rstrip(" ,")  # el PDF corta la cola de algunos nombres
            if not re.search(SOCIEDAD_O_BODEGA + r"|cooperativa|vin[ií]cola", titulo, flags=re.I) and re.search(NOMBRE_PILA, titulo, flags=re.I):
                fuera += 1; continue
            nombre, razon = nombre_y_razon(capital(titulo))
            clave = (slug(titulo), slug(poblacion))
            b = vistas.setdefault(clave, {"id": f"{slug(poblacion)}-{slug(nombre)}", "nombre": nombre, **({"razon_social": capital(titulo)} if razon else {}), "zonas": ["la-mancha"],
                                          "municipio": poblacion, "provincia": provincia, "ccaa": "Castilla-La Mancha", "detalle": "basico", "verificado": True, "fuentes": []})
            if not any(x["url"] == url for x in b["fuentes"]):
                b["fuentes"].append({"url": url, "fecha": FECHA, "que": f"registro de bodegas {registro} del Consejo Regulador, {provincia}"})
    bodegas = list(vistas.values())
    guardar("castilla-la-mancha.json", bodegas, "la-mancha")
    import collections
    print(f"  líneas a nombre de una persona física, no cargadas: {fuera}; por provincia: {dict(collections.Counter(b['provincia'] for b in bodegas))}")


# ---------------------------------------------------------------- Rueda: fichas
def rueda_fichas(carpeta):
    """Completa las bodegas de Rueda ya cargadas con las marcas y la dirección de su ficha (dorueda.com/bodega/<slug>/).
    Las fichas que no corresponden a una bodega del listado no se añaden."""
    import unicodedata
    k = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
    destino = RAIZ / "data/bodegas/castilla-y-leon.json"
    todas = json.loads(destino.read_text(encoding="utf-8"))
    idx = {}
    for b in todas:
        if "rueda" in b["zonas"]:
            idx[k(b["nombre"])] = b
            if b.get("razon_social"):
                idx[k(b["razon_social"])] = b
    hechas, sin = 0, []
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        L = texto_plano(t)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
        titulo = limpio(h1.group(1)) if h1 else L[0].replace(" - Do Rueda", "")
        con_marca = re.fullmatch(r"(.+?,\s*S\.[AL]\.?U?\.?)\s*\((.+)\)", titulo)
        b = idx.get(k(titulo)) or (idx.get(k(con_marca.group(1))) if con_marca else None)
        if not b:
            sin.append(titulo); continue
        url = "https://dorueda.com/bodega/" + Path(f).stem + "/"
        campo_de = lambda e, fin: (L[L.index(e) + 1] if e in L and L.index(e) + 1 < len(L) and L[L.index(e) + 1] not in fin else None)
        marcas_txt = " ".join(L[L.index("Marcas") + 1:L.index("Director")]) if "Marcas" in L and "Director" in L else ""
        marcas = [m.strip(" .") for m in re.split(r",(?![^(]*\))", marcas_txt) if 1 < len(m.strip(" .")) < 80]
        calle, cp = campo_de("Dirección", ("Año de inscripción",)), campo_de("Código postal", ("Marcas",))
        cambio = False
        if marcas and "marcas" not in b:
            b["marcas"] = marcas; cambio = True
        if calle and cp and re.fullmatch(r"\d{5}", cp) and "direccion" not in b and (ES_SOCIEDAD(b.get("razon_social"), b["nombre"]) or b.get("visitas")):
            b["direccion"] = f"{calle}, {cp} {b['municipio']}"; cambio = True
        if cambio:
            hechas += 1
            if not any(q["url"] == url for q in b["fuentes"]):
                b["fuentes"].append({"url": url, "fecha": FECHA, "que": "ficha de bodega del Consejo Regulador: marcas y dirección"})
    destino.write_text(json.dumps(todas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    R = [b for b in todas if "rueda" in b["zonas"]]
    print(f"Rueda: {hechas} bodegas completadas; con marcas: {sum(1 for b in R if 'marcas' in b)}, con dirección: {sum(1 for b in R if 'direccion' in b)}; fichas sin bodega en el listado: {len(sin)}")


# ---------------------------------------------------------------- Bierzo
def bierzo(carpeta):
    """carpeta/f/<n>.html (fichas de crdobierzo.es/es/bodegas-y-vinos/<slug>/<n>/) y carpeta/mapa.txt («n ruta» por línea)."""
    carpeta = Path(carpeta)
    rutas = dict(l.split(" ", 1) for l in (carpeta / "mapa.txt").read_text().splitlines() if " " in l)
    bodegas, fuera = [], []
    for f in sorted(glob.glob(str(carpeta / "f" / "*.html"))):
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        L = texto_plano(t)
        j = next((k for k, x in enumerate(L) if x.startswith("Búsqueda de bodegas")), None)
        if j is None:
            fuera.append("ficha vacía"); continue
        i = max(k for k in range(j) if L[k] == "Certificación") + 1
        titulo, B = L[i], L[i + 1:j]
        if not re.search(SOCIEDAD_O_BODEGA, titulo, flags=re.I) and re.search(NOMBRE_PILA, titulo, flags=re.I):
            fuera.append("titular persona física"); continue
        nombre, razon = nombre_y_razon(capital(titulo))
        k = next((n for n, l in enumerate(B) if re.match(r"^\d{5} \S", l)), None)
        cp, municipio = (B[k][:5], B[k][6:].strip()) if k is not None else (None, None)
        calle = B[k - 1] if k else None
        sitio = next((web(B[n + 1]) for n, l in enumerate(B[:-1]) if l == "Web:"), None)
        b = {"id": f"{slug(municipio or 'bierzo')}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = ["bierzo"]
        if calle and municipio and ES_SOCIEDAD(razon, nombre):
            b["direccion"] = f"{calle}, {cp} {municipio}"
        if municipio:
            b["municipio"] = municipio
        b.update(provincia="León", ccaa="Castilla y León")
        if sitio:
            b["web"] = sitio
        b.update(detalle="basico", verificado=True, fuentes=[{"url": "https://www.crdobierzo.es/" + rutas[Path(f).stem].strip(), "fecha": FECHA, "que": "ficha de bodega del Consejo Regulador"}])
        bodegas.append(b)
    # contraste con el listado de operadores certificados (PDF del Consejo pasado a texto): estar en el directorio no equivale a tener certificado vigente
    cert = carpeta / "certificados.txt"
    if cert.exists():
        import unicodedata
        URL_CERT = "https://www.crdobierzo.es/documentos/certificacion_clasificacion/files/LOC-04%20LISTADO%20DE%20OPERADORES%20CERTIFICADOS%2005_11_2026.pdf"
        def llano(t):
            t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
            t = re.sub(r"\b(s\. ?l\.? ?u?\.?|s\. ?a\.? ?u?\.?|s\. ?coop\.?|s\.a\.t\.?|c\.? ?b\.?)(?=\W|$)", "", t)
            return re.sub(r"[^a-z0-9]", "", t)
        def nucleo(t):
            t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
            return llano(re.sub(r"^((bodegas?|vinedos|vinos|y|e)\s+)+|(\s+(vinedos|bodegas?|y|e))+$", "", t))
        crudo = cert.read_text(encoding="utf-8")
        T = llano(" ".join(re.split(r"\s{3,}", l.strip())[0] for l in crudo.splitlines() if l.strip() and not l.startswith(" " * 18)))
        sin_cert = 0
        for b in bodegas:
            claves = [llano(b["nombre"]), nucleo(b["nombre"])] + ([llano(b["razon_social"])] if b.get("razon_social") else [])
            if any(len(c) > 4 and c in T for c in claves):
                b["fuentes"].append({"url": URL_CERT, "fecha": FECHA, "que": "figura en el listado de operadores certificados del Consejo Regulador (actualizado el 05/11/2026)"})
            else:
                b["verificado"] = False
                b["fuentes"][0]["que"] += "; no se ha localizado en el listado de operadores certificados de 05/11/2026"
                sin_cert += 1
        print(f"  en el listado de operadores certificados: {len(bodegas) - sin_cert} de {len(bodegas)}; sin localizar: {[b['nombre'] for b in bodegas if not b['verificado']]}")
    guardar("castilla-y-leon.json", bodegas, "bierzo")
    import collections
    print(f"  no cargadas: {dict(collections.Counter(fuera))}; con municipio: {sum(1 for b in bodegas if 'municipio' in b)}, con web: {sum(1 for b in bodegas if 'web' in b)}, con dirección: {sum(1 for b in bodegas if 'direccion' in b)}")


# ---------------------------------------------------------------- Arlanza
PALENCIA_ARLANZA = ("Torquemada", "Palenzuela", "Herreras Valdecañas")
SOLO_APELLIDOS_ARLANZA = ("Araus Ballesteros",)  # dos apellidos sin forma jurídica: puede ser una persona


def arlanza(ruta):
    """Página «Listado de bodegas» del Consejo Regulador: una línea «Nombre (Municipio)» por bodega."""
    URL = "https://arlanza.org/bodegas-y-productores/"
    L = texto_plano(Path(ruta).read_text(encoding="utf-8", errors="ignore"))
    L = L[L.index("Bodegas & Productores") + 1:] if "Bodegas & Productores" in L else L
    bodegas, fuera = [], 0
    for l in L:
        m = re.fullmatch(r"(.+?)\s*\(([^()]+)\)", l)
        if not m:
            continue
        titulo, municipio = m.group(1).replace(". S.L.", ", S.L."), m.group(2).strip()
        if not re.search(SOCIEDAD_O_BODEGA, titulo, flags=re.I) and re.search(NOMBRE_PILA, titulo, flags=re.I):
            fuera += 1; continue
        if titulo in SOLO_APELLIDOS_ARLANZA:
            fuera += 1; continue
        nombre, razon = nombre_y_razon(titulo)
        partido = re.fullmatch(r"(Bodega Covarrubias) - (Ameotur, S\.L\.)", titulo)  # nombre comercial y sociedad distintos
        if partido:
            nombre, razon = partido.groups()
        b = {"id": f"{slug(municipio)}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b.update(zonas=["arlanza"], municipio=municipio, provincia="Palencia" if municipio in PALENCIA_ARLANZA else "Burgos", ccaa="Castilla y León",
                 detalle="basico", verificado=True, fuentes=[{"url": URL, "fecha": FECHA, "que": "listado de bodegas del Consejo Regulador"}])
        bodegas.append(b)
    guardar("castilla-y-leon.json", bodegas, "arlanza")
    print(f"  titulares persona física no cargados: {fuera}")


# ---------------------------------------------------------------- Cigales, León, Cebreros y Arribes (fichas sencillas)
def _ficha_simple(zona, nombre, municipio, provincia, url, calle=None, cp=None, sitio=None, marcas=None, que="ficha de bodega del Consejo Regulador", ccaa="Castilla y León", visitas=None, publica=False):
    nombre, razon = nombre_y_razon(capital(nombre))
    if municipio:
        municipio = re.sub(r"\s+-\s+(Zamora|Salamanca)$", "", municipio).strip(" –-,")
        municipio = re.sub(r" (De|Del|La|Las|Los) ", lambda m: m.group(0).lower(), municipio)
        municipio = {"Navatalgordos": "Navatalgordo"}.get(municipio, municipio)  # errata de la fuente
    b = {"id": f"{slug(municipio or zona)}-{slug(nombre)}", "nombre": nombre}
    if razon:
        b["razon_social"] = razon
    b["zonas"] = [zona]
    if calle and cp and municipio and (ES_SOCIEDAD(razon, nombre) or publica):
        b["direccion"] = f"{calle}, {cp} {municipio}"
    if municipio:
        b["municipio"] = municipio
    b.update(provincia=provincia, ccaa=ccaa)
    if sitio:
        b["web"] = sitio
    if visitas:
        b["visitas"] = True
        b["experiencias"] = [{"tipo": "visita", "detalle": visitas, "fuentes": [{"url": url, "fecha": FECHA}]}]
    if marcas:
        b["marcas"] = marcas
    b.update(detalle="basico", verificado=True, fuentes=[{"url": url, "fecha": FECHA, "que": que}])
    return b


def _persona(titulo):
    return not re.search(SOCIEDAD_O_BODEGA, titulo, flags=re.I) and bool(re.search(NOMBRE_PILA, titulo, flags=re.I))


def cigales(carpeta):
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        L = texto_plano(Path(f).read_text(encoding="utf-8", errors="ignore"))
        if "Menú" not in L or "Contacto" not in L:
            fuera += 1; continue
        fin0 = L.index("Volver a bodegas") if "Volver a bodegas" in L else len(L)
        j = max(n for n, x in enumerate(L[:fin0]) if x == "Contacto")
        crudo = Path(f).read_text(encoding="utf-8", errors="ignore")
        hs = [limpio(h) for h in re.findall(r"<h[12][^>]*>(.*?)</h[12]>", crudo, flags=re.S)]
        titulo = next((h for h in hs if h and "D.O. Cigales" not in h and "Denominación de Origen" not in h and h not in ("Marcas de vino", "Contacto")), "")
        if not titulo:
            fuera += 1; continue
        if _persona(titulo):
            fuera += 1; continue
        marcas = [m for m in L[L.index("Marcas de vino") + 1:j] if len(m) < 60] if "Marcas de vino" in L[:j] else []
        fin = L.index("Volver a bodegas") if "Volver a bodegas" in L else len(L)
        B = L[j + 1:fin]
        d = next((re.fullmatch(r"(.+?),\s*(\d{5})\s+(.+?),\s*(Valladolid|Palencia)\.?", x) for x in B if re.search(r"\d{5}", x)), None)
        sitio = next((web(x) for x in B if re.fullmatch(r"(www\.)?[\w-]+(\.[\w-]+)+/?", x) and "@" not in x), None)
        calle, cp, municipio, provincia = d.groups() if d else (None, None, None, "Valladolid")
        bodegas.append(_ficha_simple("cigales", titulo, municipio, provincia, "https://do-cigales.es/bodegas/" + Path(f).stem + "/", calle, cp, sitio, marcas))
    guardar("castilla-y-leon.json", bodegas, "cigales")
    print(f"  no cargadas: {fuera}; con municipio: {sum(1 for b in bodegas if 'municipio' in b)}, con marcas: {sum(1 for b in bodegas if 'marcas' in b)}, con web: {sum(1 for b in bodegas if 'web' in b)}")


def leon(carpeta):
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        L = texto_plano(Path(f).read_text(encoding="utf-8", errors="ignore"))
        titulo = re.sub(r"\s*-\s*DO LEÓN$", "", L[0]).strip() if L else ""
        k = L.index("Dirección") if "Dirección" in L else None
        d = re.search(r"^:?\s*(.+?)[,.–-]?\s+(\d{5})[;,]?\s+(.+?)[,.]\s*(LEÓN|VALLADOLID|ZAMORA)", L[k + 1], flags=re.I) if k is not None and k + 1 < len(L) else None
        if not titulo or not d:
            fuera += 1; continue
        w = L.index("Web") if "Web" in L else None
        sitio = next((web(x) for x in (L[w + 1:w + 4] if w is not None else []) if "." in x and "@" not in x and x != ":"), None)
        calle, cp, municipio, provincia = d.groups()
        bodegas.append(_ficha_simple("leon", titulo, municipio.strip(), {"león": "León", "valladolid": "Valladolid", "zamora": "Zamora"}[provincia.lower()], "https://doleon.es/" + Path(f).stem + "/", calle.strip(), cp, sitio))
    guardar("castilla-y-leon.json", bodegas, "leon")
    print(f"  no cargadas: {fuera}; con web: {sum(1 for b in bodegas if 'web' in b)}")


def cebreros(carpeta):
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        L = texto_plano(Path(f).read_text(encoding="utf-8", errors="ignore"))
        m = re.fullmatch(r"(.+?)(?:(?: - |, )([^,-]+?))? - DOP Cebreros", L[0]) if L else None
        if not m or _persona(m.group(1)):
            fuera += 1; continue
        bodegas.append(_ficha_simple("cebreros", m.group(1), m.group(2), "Ávila", "https://dopcebreros.com/bodega/" + Path(f).stem, que="ficha de bodega del Consejo Regulador: nombre y municipio"))
    guardar("castilla-y-leon.json", bodegas, "cebreros")
    print(f"  no cargadas: {fuera}")


def arribes(carpeta):
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        L = texto_plano(Path(f).read_text(encoding="utf-8", errors="ignore"))
        if "Dirección:" not in L:
            fuera += 1; continue
        k = L.index("Dirección:")
        titulo = re.split(r"\s+[–-]\s+Consejo Regulador", L[0])[0].strip()
        B = L[k + 1:k + 5]
        n = next((i for i, x in enumerate(B) if re.match(r"^\d{5},? \S", x)), None)
        if not titulo or _persona(titulo) or n is None or B[n][:2] not in ("49", "37"):
            fuera += 1; continue
        marcas = []
        if "Vinos que comercializa:" in L:
            for x in L[L.index("Vinos que comercializa:") + 1:]:
                if re.search(r"\d{3}|@", x) or len(x) > 60:
                    break
                marcas.append(x)
        bodegas.append(_ficha_simple("arribes", titulo, re.sub(r"\s*\((Zamora|Salamanca)\)$", "", B[n][5:].strip(" ,")), "Zamora" if B[n][:2] == "49" else "Salamanca", "https://doarribes.es/" + Path(f).stem + "/", " ".join(B[:n]) or None, B[n][:5], None, marcas))
    guardar("castilla-y-leon.json", bodegas, "arribes")
    print(f"  no cargadas: {fuera}; con marcas: {sum(1 for b in bodegas if 'marcas' in b)}")


# ---------------------------------------------------------------- Somontano, Jumilla, Navarra y Valdepeñas
def somontano(carpeta):
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        L = texto_plano(Path(f).read_text(encoding="utf-8", errors="ignore"))
        titulo = re.sub(r"\s*-\s*D\.O\. Somontano$", "", L[0]).strip() if L else ""
        n = next((i for i, x in enumerate(L) if re.fullmatch(r"\d{5} .+ \(Huesca\)", x)), None)
        if not titulo or _persona(titulo) or n is None:
            fuera += 1; continue
        municipio = capital(re.fullmatch(r"\d{5} (.+) \(Huesca\)", L[n]).group(1))
        sitio = next((web(x) for x in L[n + 1:n + 4] if x.startswith(("http", "www."))), None)
        v = L.index("VISITAS:") if "VISITAS:" in L else None
        visita = "Visitas, según la ficha del Consejo Regulador" if v is not None and v + 1 < len(L) and L[v + 1].lower().startswith(("si", "sí")) else None
        bodegas.append(_ficha_simple("somontano", titulo, municipio, "Huesca", "https://dosomontano.com/bodega/" + Path(f).stem + "/", L[n - 1], L[n][:5], sitio, ccaa="Aragón", visitas=visita, publica=bool(visita)))
    guardar("aragon.json", bodegas, "somontano")
    print(f"  no cargadas: {fuera}; con web: {sum(1 for b in bodegas if 'web' in b)}, con dirección: {sum(1 for b in bodegas if 'direccion' in b)}, visitables: {sum(1 for b in bodegas if b.get('visitas'))}")


def jumilla(carpeta):
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        L = texto_plano(Path(f).read_text(encoding="utf-8", errors="ignore"))
        if "NUESTRAS BODEGAS" not in L or "Municipio de la bodega:" not in L:
            fuera += 1; continue
        titulo = L[L.index("NUESTRAS BODEGAS") + 1]
        k = L.index("Municipio de la bodega:")
        municipio = L[k + 1]
        n = next((i for i, x in enumerate(L[k:k + 12], k) if re.fullmatch(r"\d{5} .+ \((Murcia|Albacete)\)", x)), None)
        if _persona(titulo) or n is None:
            fuera += 1; continue
        provincia = re.search(r"\((Murcia|Albacete)\)", L[n]).group(1)
        if len(municipio) > 40:  # la ficha no trae el municipio y la línea siguiente es la descripción: se toma el de la línea postal
            municipio = capital(re.fullmatch(r"\d{5} (.+) \((Murcia|Albacete)\)", L[n]).group(1))
        municipio = {"Fuenteálamo": "Fuente-Álamo"}.get(municipio, municipio)
        sitio = next((web(x) for x in L[n + 1:n + 6] if x.startswith(("http", "www."))), None)
        fin = L.index("NUESTROS VINOS") if "NUESTROS VINOS" in L else len(L)
        visita = None  # las etiquetas «Enoturismo» y «Tienda online» salen en todas las fichas: no distinguen a la bodega
        bodegas.append(_ficha_simple("jumilla", titulo, municipio, provincia, "https://jumilla.wine/bodegas_cpt/" + Path(f).stem + "/", " ".join(L[k + 3:n]) if n > k + 3 else L[n - 1], L[n][:5], sitio,
                                     ccaa="Región de Murcia" if provincia == "Murcia" else "Castilla-La Mancha", visitas=visita, publica=bool(visita)))
    guardar("jumilla.json", bodegas, "jumilla")
    import collections
    print(f"  no cargadas: {fuera}; por provincia: {dict(collections.Counter(b['provincia'] for b in bodegas))}; con web: {sum(1 for b in bodegas if 'web' in b)}, visitables: {sum(1 for b in bodegas if b.get('visitas'))}")


def navarra(carpeta):
    """Las fichas del Consejo dan calle pero no municipio ni código postal: solo se cargan nombre, web y enoturismo."""
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        t = Path(f).read_text(encoding="utf-8", errors="ignore")
        L = texto_plano(t)
        titulo = re.sub(r"\s*-\s*D\.O\.\s?Navarra$", "", L[0]).strip() if L else ""
        if not titulo or _persona(titulo):
            fuera += 1; continue
        w = re.search(r'href="(https?://[^"]+)"[^>]*>\s*(?:<[^>]+>\s*)*ACCEDER A LA WEB', t)
        visita = None  # el bloque «Enoturismo» aparece en todas las fichas
        bodegas.append(_ficha_simple("navarra", titulo, None, "Navarra", "https://navarrawine.com/bodegas/" + Path(f).stem + "/", sitio=web(w.group(1)) if w else None, ccaa="Navarra", visitas=visita,
                                     que="ficha de bodega del Consejo Regulador; la ficha no indica el municipio"))
    guardar("navarra.json", bodegas, "navarra")
    print(f"  no cargadas: {fuera}; con web: {sum(1 for b in bodegas if 'web' in b)}, visitables: {sum(1 for b in bodegas if b.get('visitas'))}")


def valdepenas(carpeta):
    bodegas, fuera = [], 0
    for f in sorted(glob.glob(str(Path(carpeta) / "*.html"))):
        L = texto_plano(Path(f).read_text(encoding="utf-8", errors="ignore"))
        titulo = re.split(r"\s+[–-]\s+Asociación Interprofesional", L[0])[0].strip() if L else ""
        n = next((i for i, x in enumerate(L) if re.fullmatch(r"\d{5} .+ \(Ciudad Real\)", x)), None)
        if not titulo or _persona(titulo) or n is None:
            fuera += 1; continue
        bodegas.append(_ficha_simple("valdepenas", titulo, re.fullmatch(r"\d{5} (.+) \(Ciudad Real\)", L[n]).group(1), "Ciudad Real", "https://dovaldepenas.es/" + Path(f).stem + "/", L[n - 1], L[n][:5],
                                     ccaa="Castilla-La Mancha", que="ficha de bodega de la Asociación Interprofesional de la DO Valdepeñas"))
    guardar("castilla-la-mancha.json", bodegas, "valdepenas")
    print(f"  no cargadas: {fuera}")


# ---------------------------------------------------------------- Cariñena
def carinena(ruta):
    """Texto «Nombre|Municipio» copiado de carinenawines.com/bodegas/ con el navegador: el listado se pinta con JavaScript."""
    URL = "https://carinenawines.com/bodegas/"
    bodegas, fuera = [], []
    for l in Path(ruta).read_text(encoding="utf-8").splitlines():
        if "|" not in l:
            continue
        titulo, municipio = (x.strip() for x in l.split("|", 1))
        if _nombre_completo(titulo):
            fuera.append(titulo); continue
        nombre = titulo
        b = _ficha_simple("carinena", nombre, municipio, "Zaragoza", URL, ccaa="Aragón", que="directorio de bodegas del Consejo Regulador, leído con navegador")
        if titulo == "CARE":
            b["nombre"], b["id"] = "CARE", f"{slug(municipio)}-care"
        bodegas.append(b)
    guardar("aragon.json", bodegas, "carinena")
    print(f"  no cargadas por ser el nombre y los dos apellidos de una persona: {len(fuera)}")


# ---------------------------------------------------------------- Penedès
PILA_AMPLIA = r"^(francisco|manuel|roberto|ignacio|romeo|jos[eé]|juan|pedro|luis|antonio|jaume|joan|josep|pere|miquel|julia|f[eè]lix|agust[ií]|oriol|ramon|carles)\b"
TARRAGONA_PENEDES = ("Llorenç del Penedès", "El Vendrell", "Santa Oliva", "El Montmell", "Sant Jaume dels Domenys", "Vila-rodona", "El Pla de Manlleu")


def _nombre_completo(t):
    """Nombre de pila y dos apellidos, sin palabra comercial: se trata como persona. «Nombre Apellido» se deja como nombre comercial."""
    partes = [x for x in t.split() if x.lower() not in ("i", "y", "de", "del", "la")]
    return len(partes) >= 3 and bool(re.search(PILA_AMPLIA, t, flags=re.I)) and not re.search(SOCIEDAD_O_BODEGA + r"|viticultors|vins|mas\b|can\b|heretat|fam[ií]lia", t, flags=re.I)


def penedes(ruta):
    """Texto «Nombre|Localidad» copiado de dopenedes.cat/es/bodegas/ con el navegador (el sitio no responde a peticiones directas)."""
    URL = "https://dopenedes.cat/es/bodegas/"
    bodegas, fuera = [], []
    for l in Path(ruta).read_text(encoding="utf-8").splitlines():
        if "|" not in l:
            continue
        titulo, localidad = (x.strip() for x in l.split("|", 1))
        if _nombre_completo(titulo):
            fuera.append(titulo); continue
        b = _ficha_simple("penedes", titulo, localidad, "Tarragona" if localidad in TARRAGONA_PENEDES else "Barcelona", URL, ccaa="Cataluña",
                          que="directorio de productores del Consejo Regulador, leído con navegador; da la localidad, que puede ser un núcleo y no el municipio, y la provincia se asigna por ella")
        bodegas.append(b)
    guardar("cataluna.json", bodegas, "penedes")
    print(f"  no cargadas por ser el nombre y los dos apellidos de una persona: {len(fuera)} {fuera}")


NOTA_LOCALIDAD = "; da la localidad, que puede ser un núcleo y no el municipio"


def _cabecera(crudo):
    return next((limpio(h) for h in re.findall(r"<h1[^>]*>(.*?)</h1>", crudo, flags=re.S) if limpio(h)), "")


def priorat(carpeta):
    """Fichas de doqpriorat.org/es/bodegas/ (urls.txt con la dirección de cada ficha, fNNN.html en el mismo orden)."""
    urls = (Path(carpeta) / "urls.txt").read_text().split()
    bodegas, fuera = [], []
    for n, url in enumerate(urls, 1):
        crudo = (Path(carpeta) / f"f{n:03d}.html").read_text(encoding="utf-8", errors="ignore")
        L = texto_plano(crudo)
        titulo = _cabecera(crudo)
        if not titulo or "Información de la bodega" not in L:
            fuera.append(url); continue
        if _nombre_completo(titulo):
            fuera.append(titulo); continue
        I = L[L.index("Información de la bodega"):]
        I = I[:I.index("Consell Regulador de la DOQ Priorat")] if "Consell Regulador de la DOQ Priorat" in I else I
        dato = lambda k: next((I[i + 1] for i, x in enumerate(I[:-1]) if x == k), None)
        visita = None
        if "Visitas" in L:
            v = L[L.index("Visitas") + 1]
            if v not in ("Idiomas:", "Información de la bodega") and not re.search(r"\bno\b.*visit", v, flags=re.I):
                visita = "Visitas, según la ficha del Consejo Regulador"
        b = _ficha_simple("priorat", titulo, {"Vilella Baixa": "La Vilella Baixa"}.get(dato("Población:"), dato("Población:")), "Tarragona", url, calle=dato("Dirección:"), cp=dato("Código postal:"), sitio=web(dato("Web:")) if dato("Web:") else None,
                          ccaa="Cataluña", visitas=visita, publica=bool(visita) and not _persona(titulo), que="ficha de bodega del Consejo Regulador" + NOTA_LOCALIDAD)
        bodegas.append(b)
    guardar("cataluna.json", bodegas, "priorat")
    print(f"  no cargadas: {len(fuera)} {fuera}")


def emporda(carpeta):
    """Fichas de doemporda.cat/ca/els-cellers.html (urls.txt y fNNN.html en el mismo orden)."""
    urls = (Path(carpeta) / "urls.txt").read_text().split()
    bodegas, fuera = [], []
    for n, url in enumerate(urls, 1):
        crudo = (Path(carpeta) / f"f{n:03d}.html").read_text(encoding="utf-8", errors="ignore")
        L = texto_plano(crudo)
        titulo = _cabecera(crudo)
        fin = L.index("Com arribar") if "Com arribar" in L else len(L)
        i = next((k for k in range(fin - 1, -1, -1) if re.match(r"^(17\d{3}),\s*(.+)$", L[k])), None)
        if not titulo or i is None or _nombre_completo(titulo):
            fuera.append(titulo or url); continue
        cp, localidad = re.match(r"^(17\d{3}),\s*(.+)$", L[i]).groups()
        sitio = next((x for x in L[i + 1:fin] if re.match(r"^(https?://|www\.)\S+\.\S+$", x)), None)
        visita = "Visitas, según la ficha del Consejo Regulador" if any(x in ("Preu:", "Idiomes:") for x in L[:i]) else None
        b = _ficha_simple("emporda", titulo, localidad.strip(), "Girona", url, calle=L[i - 1] if i and not re.search(r"@|^\+?[\d ]{9,}$", L[i - 1]) else None, cp=cp,
                          sitio=web(sitio) if sitio else None, ccaa="Cataluña", visitas=visita, publica=bool(visita) and not _persona(titulo),
                          que="ficha de bodega del Consejo Regulador" + NOTA_LOCALIDAD)
        bodegas.append(b)
    guardar("cataluna.json", bodegas, "emporda")
    print(f"  no cargadas: {len(fuera)} {fuera}")


MUNICIPIOS_JEREZ = {"Jerez de la Frontera": "Cádiz", "Sanlúcar de Barrameda": "Cádiz", "El Puerto de Santa María": "Cádiz", "Chipiona": "Cádiz", "Trebujena": "Cádiz", "Rota": "Cádiz",
                    "Chiclana de la Frontera": "Cádiz", "Puerto Real": "Cádiz", "Lebrija": "Sevilla"}


def jerez(ruta):
    """Listado de bodegas de sherry.wine (registros del Consejo Regulador, común a Jerez y a Manzanilla; aquí se asigna solo Jerez)."""
    URL = "https://www.sherry.wine/es/vinos-de-jerez/bodegas/listado-bodegas"
    L = texto_plano(Path(ruta).read_text(encoding="utf-8", errors="ignore"))
    idx = [i for i, x in enumerate(L) if x == "Más Info"]
    bodegas, fuera = [], []
    for n, i in enumerate(idx):
        titulo, razon = L[i - 2], L[i - 1]
        fin = (idx[n + 1] - 2) if n + 1 < len(idx) else i + 6
        B = L[i + 1:fin]
        if len(B) < 3 or _nombre_completo(titulo):
            fuera.append(titulo); continue
        calle, lugar, postal = B[0], B[1], B[2]
        municipio = next((m for m in MUNICIPIOS_JEREZ if m.lower() in lugar.lower() or m.lower().replace("el puerto", "puerto") in lugar.lower()), None)
        cp = re.match(r"^(\d{5})\b", postal)
        sitio = next((x for x in B[3:] if re.match(r"^(https?://)?[\w.-]+\.[a-z]{2,}(/\S*)?$", x) and "@" not in x), None)
        nombre = (titulo.split(" / ")[0] if " / " in titulo else titulo).replace("AC WINES & SPIRITS SL", "AC Wines & Spirits SL")
        b = _ficha_simple("jerez-xeres-sherry", nombre, municipio, MUNICIPIOS_JEREZ.get(municipio, "Cádiz"), URL, calle=None if "None" in calle else calle.strip(" ,"), cp=cp.group(1) if cp else None,
                          sitio=web(sitio) if sitio else None, ccaa="Andalucía", que="listado de bodegas inscritas del Consejo Regulador, común a Jerez y a Manzanilla-Sanlúcar; no dice en cuál de las dos elabora cada una")
        if razon != titulo and re.search(r"\b(S\.?\s?L\.?U?|S\.?\s?A\.?U?|S\.?\s?C\.?\s?A|S\.?\s?Coop)\b\.?", razon, flags=re.I) and "razon_social" not in b:
            b["razon_social"] = razon
            if cp and municipio and "None" not in calle and "direccion" not in b:
                b["direccion"] = f"{calle.strip(' ,')}, {cp.group(1)} {municipio}"
        bodegas.append(b)
    guardar("andalucia.json", bodegas, "jerez-xeres-sherry")
    print(f"  no cargadas: {len(fuera)} {fuera}")


def montsant(ruta):
    """Texto «Nombre|Localidad» sacado con el navegador del directorio de domontsant.com (solo se pinta con JavaScript)."""
    URL = "https://www.domontsant.com/directori-de-cellers/"
    bodegas, fuera = [], []
    for l in Path(ruta).read_text(encoding="utf-8").splitlines():
        if "|" not in l:
            continue
        titulo, localidad = (x.strip() for x in l.split("|", 1))
        if _nombre_completo(titulo):
            fuera.append(titulo); continue
        bodegas.append(_ficha_simple("montsant", titulo, localidad, "Tarragona", URL, ccaa="Cataluña", que="directorio de bodegas del Consejo Regulador, leído con navegador" + NOTA_LOCALIDAD))
    guardar("cataluna.json", bodegas, "montsant")
    print(f"  no cargadas: {len(fuera)} {fuera}")


k_min = lambda t: re.sub(r"[^a-z0-9]", "", __import__("unicodedata").normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
MUNICIPIOS_UTIEL = ("Caudete de las Fuentes", "Camporrobles", "Fuenterrobles", "Requena", "Siete Aguas", "Sinarcas", "Utiel", "Venta del Moro", "Villargordo del Cabriel")


def utiel_requena(carpeta):
    """Listados en PDF del Consejo pasados a texto: ur-emb.txt (embotelladoras certificadas) y ur-otr.txt (inscritas sin certificar)."""
    FUENTES = (("ur-emb.txt", "https://utielrequena.org/wp-content/uploads/2026/11/47-LISTADO-BODEGAS-EMBOTELLADORAS-02-12-2026.pdf", "listado de bodegas embotelladoras certificadas del Consejo Regulador (02/12/2026)", True),
               ("ur-otr.txt", "https://utielrequena.org/wp-content/uploads/2026/07/05-LISTADO-OTRAS-BODEGAS-18-07-2026.pdf", "listado de bodegas inscritas, sin certificar en ningún alcance (18/07/2026)", False))
    bodegas, fuera, vistos = [], [], set()
    for fichero, url, que, certificada in FUENTES:
        L = [re.sub(r"\s+", " ", l).strip() for l in (Path(carpeta) / fichero).read_text(encoding="utf-8").splitlines()]
        L = [l for l in L if l and not re.fullmatch(r"\d+|\d\d\.\d\d\.\d{4}", l)]
        for i, l in enumerate(L):
            if not l.startswith("Dirección:") or i == 0:
                continue
            ini = i
            while ini > 0 and not re.match(r"^(Teléfono|Email|Web|Certificado|Dirección)", L[ini - 1]) and not re.search(r"ningún alcance$|y crianza\.$", L[ini - 1]) and i - ini < 4:
                ini -= 1
            titulo = " ".join(L[ini:i])
            j = i + 1
            direccion = l[len("Dirección:"):].strip()
            while j < len(L) and not re.match(r"^(Teléfono|Email|Web|Alcances|Certificado|Dirección)", L[j]) and not L[j].isupper():
                direccion += " " + L[j]; j += 1
            bloque = L[i:i + 9]
            fin = next((n for n, x in enumerate(bloque[1:], 1) if x.startswith("Dirección:")), len(bloque))
            sitio = next((x[4:].strip() for x in bloque[:fin] if x.startswith("Web:")), None)
            grupos = re.findall(r"\(([^()]+)\)", titulo)
            legal = re.sub(r"\s*[;,]?\s*\([^()]*\)", "", titulo).strip(" ;,")
            comercial = grupos[0] if len(grupos) == 1 else None  # con varios nombres comerciales se usa la razón social
            es_sociedad = bool(re.search(r"\b(S\.?\s?L\.?U?|S\.?\s?A\.?T?|S\.?\s?C\.?V?|COOP\.?\s?V?|C\.?B)\b\.?", legal))
            nombre = comercial or legal
            if not comercial and not es_sociedad and (_nombre_completo(capital(legal)) or _persona(capital(legal))):
                fuera.append(legal); continue
            lugares = re.findall(r"([^,;:(]+?)\s*\((\d{5})\)", direccion)
            municipio, cp = (lugares[0][0].strip(), lugares[0][1]) if lugares else (None, None)
            municipio = next((x for x in MUNICIPIOS_UTIEL if municipio and k_min(x) == k_min(municipio)), None)
            calle = re.sub(r"^Bodega:\s*", "", direccion.split(";")[0])
            calle = re.sub(r",?\s*[^,]+\(\d{5}\).*$", "", calle).strip(" ,") if municipio else None
            b = _ficha_simple("utiel-requena", nombre, municipio, "Valencia", url, calle=calle if es_sociedad else None, cp=cp, sitio=web(sitio) if sitio else None, ccaa="Comunitat Valenciana", que=que, publica=es_sociedad)
            if comercial and es_sociedad:
                b["razon_social"] = capital(legal)
            if b["id"] in vistos:
                continue
            vistos.add(b["id"]); bodegas.append(b)
    guardar("comunitat-valenciana.json", bodegas, "utiel-requena")
    print(f"  no cargadas por ser persona física sin nombre comercial: {len(fuera)}")


def terra_alta(ruta):
    """Nombres de bodega del catálogo de vinos del Consejo (PDF pasado a texto con pdftotext -layout). El catálogo no da municipio."""
    URL = "https://www.doterraalta.com/wp-content/uploads/2026/10/DOTA-Cataleg-Vins-Setembre-2026.pdf"
    QUE = "catálogo de vinos del Consejo Regulador (septiembre de 2026); solo incluye las bodegas que venden a través de él y no da municipio"
    nombres = [l.strip() for l in Path(ruta).read_text(encoding="utf-8").splitlines()
               if re.match(r"^ {0,12}[A-ZÀ-Ü0-9][A-ZÀ-Ü0-9 '’&.\-·,]{3,}$", l.rstrip()) and not re.search(r"CELLER +MARCA|CONDICIONS", l) and l.strip() != "CELLER"]
    destino = RAIZ / "data/bodegas/cataluna.json"
    todas = [b for b in json.loads(destino.read_text(encoding="utf-8")) if b["zonas"] != ["terra-alta"]]
    for b in todas:
        if "terra-alta" in b["zonas"]:
            b["zonas"].remove("terra-alta"); b["fuentes"] = [f for f in b["fuentes"] if f["url"] != URL]
    por_nombre = {k_min(re.sub(r"\b(celler|cellers|vins)\b", "", b["nombre"], flags=re.I)): b for b in todas}
    nuevas = sumadas = 0
    for n in dict.fromkeys(nombres):
        titulo = re.sub(r"\bD'", "d'", capital(n)).replace(" De ", " de ").replace(" Del ", " del ")
        previa = por_nombre.get(k_min(re.sub(r"\b(celler|cellers|vins)\b", "", titulo, flags=re.I)))
        if previa:
            previa["zonas"].append("terra-alta"); previa["fuentes"].append({"url": URL, "fecha": FECHA, "que": QUE}); sumadas += 1; continue
        if _nombre_completo(titulo):
            continue
        todas.append(_ficha_simple("terra-alta", titulo, None, "Tarragona", URL, ccaa="Cataluña", que=QUE)); nuevas += 1
    destino.write_text(json.dumps(todas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"terra-alta: {nuevas} bodegas nuevas y {sumadas} ya cargadas en otra zona a las que se añade Terra Alta")


def montilla_moriles(ruta):
    """Texto «Nombre|Municipio|Provincia» leído con el navegador en montillamoriles.es/bodegas/ (tres páginas que solo se pintan con JavaScript).
    Al transcribir se dejaron fuera 4 personas físicas («Apellidos, Nombre»), 3 entradas que son solo una inicial o dos apellidos y 1 fabricante de vinagres;
    se corrigieron tildes evidentes y el nombre oficial de dos municipios (Doña Mencía, Fuente de Piedra, Montalbán de Córdoba)."""
    URL = "https://www.montillamoriles.es/bodegas/"
    bodegas = []
    for l in Path(ruta).read_text(encoding="utf-8").splitlines():
        if l.count("|") != 2:
            continue
        titulo, municipio, provincia = (x.strip() for x in l.split("|"))
        bodegas.append(_ficha_simple("montilla-moriles", titulo, municipio, provincia, URL, ccaa="Andalucía",
                                     que="directorio de bodegas del Consejo Regulador, leído con navegador; algunas tienen la sede fuera de la zona de producción"))
    guardar("andalucia.json", bodegas, "montilla-moriles")


if __name__ == "__main__":
    {"rueda": rueda, "monterrei": monterrei, "guadiana": guadiana, "valdeorras": valdeorras, "ribeiro": ribeiro, "rias-baixas": rias_baixas, "ribeira-sacra": ribeira_sacra, "toro": toro, "rioja": rioja,
     "ribera-del-duero": ribera_del_duero, "cava": cava, "la-mancha": la_mancha, "rueda-fichas": rueda_fichas, "bierzo": bierzo, "arlanza": arlanza, "cigales": cigales, "leon": leon, "cebreros": cebreros, "arribes": arribes, "somontano": somontano, "jumilla": jumilla, "navarra": navarra, "valdepenas": valdepenas, "carinena": carinena, "penedes": penedes, "priorat": priorat, "emporda": emporda, "jerez": jerez, "montsant": montsant, "utiel-requena": utiel_requena, "terra-alta": terra_alta, "montilla-moriles": montilla_moriles}[sys.argv[1]](sys.argv[2])
