#!/usr/bin/env python3
"""Carga bodegas desde los listados públicos de tres Consejos Reguladores.

Uso:
  python3 scripts/ingesta/consejos.py rueda     rueda.html                 # https://dorueda.com/bodegas/
  python3 scripts/ingesta/consejos.py monterrei monterrei.txt              # pdftotext -layout del listado de inscritas
  python3 scripts/ingesta/consejos.py guadiana  carpeta_con_fichas_html/   # una ficha por bodega de riberadelguadiana.eu/bodegas/

No se cargan teléfonos, correos ni titulares que son personas físicas.
Lo curado a mano (experiencias, coordenadas, fundación) se conserva al recargar.
"""
import json, re, sys, html, glob, datetime
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug, RAIZ

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
LEGAL = r",?\s+(S\.?\s?L\.?(N\.E\.)?U?\.?|S\.?\s?A\.?T?\.?|S\.?\s?C\.?|S\.\s?Coop\.?|C\.?B\.?)\.?$"
CONSERVAR = ("experiencias", "coordenadas", "fundacion", "visitas", "ids_externos", "marcas")


def limpio(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def web(u):
    u = u.strip()
    if not u:
        return None
    if not u.startswith("http"):
        u = "https://" + u
    p = urlparse(u)
    return f"https://{p.netloc.lower()}{p.path if p.path else '/'}" if "." in p.netloc else None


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
    for b in bodegas:
        base, n = b["id"], 2
        while b["id"] in vistos:
            b["id"] = f"{base}-{n}"; n += 1
        vistos.add(b["id"])
        v = viejas.get(b["id"])
        if v:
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


if __name__ == "__main__":
    {"rueda": rueda, "monterrei": monterrei, "guadiana": guadiana}[sys.argv[1]](sys.argv[2])
