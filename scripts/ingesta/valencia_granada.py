"""DOP Valencia y DOP Granada, desde las fuentes de sus Consejos Reguladores.

Uso: python3 -I scripts/ingesta/valencia_granada.py <carpeta>
  <carpeta>/valencia.pdf  ← «Listado de bodegas Certificadas y Autorizadas DOP Valencia» (vinovalencia.org/certificacion/dop-valencia/)
  <carpeta>/gr/*.html     ← ficha de cada bodega en dopvinosdegranada.es (una página por bodega, enlazadas desde /bodegas)

Reglas de siempre: sin teléfonos ni correos; los titulares que son personas no se cargan salvo que la fuente dé un nombre comercial
(y entonces sin razón social); no se copian textos descriptivos. Ninguna de las dos fuentes da motivo para publicar la dirección:
Valencia no da código postal y Granada no dice la forma jurídica, así que solo se guarda la localidad.
"""
import glob, html, re, sys
from pathlib import Path
import pdfplumber
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from listas import Fichas

MARCA_V = "listado de bodegas certificadas y autorizadas del Consejo Regulador (valencia_granada.py)"
MARCA_G = "ficha de la bodega en el directorio del Consejo Regulador (valencia_granada.py)"
URL_V = "https://vinovalencia.org/certificacion/dop-valencia/"
CERT = r"[AC]/\d{3}/\d\d-\d\d"
MAYUS = "A-ZÁÉÍÓÚÑÜÀÈÒÇ"
# Grafía oficial de las localidades que la fuente escribe en mayúsculas y sin tildes
LOCALIDAD = {"TURIS": "Turís", "FONTANARS": "Fontanars dels Alforins", "BENICASSIM": "Benicàssim", "GUADASEQUIES": "Guadasséquies",
             "HUESCAR": "Huéscar", "ALBONDON": "Albondón", "TORVIZCON": "Torvizcón", "POLICAR": "Polícar", "POLOPOS": "Pólopos"}
PROVINCIA_V = {"Almassora": "Castellón", "Benicàssim": "Castellón", "Benissa": "Alicante", "Pinoso": "Alicante"}
FUERA = {"GALDAR"}  # almacén embotellador en Canarias: no es una bodega de la zona


def localidad(t):
    t = re.sub(r"\s+", " ", t).strip(" .,-")
    if t.upper() in LOCALIDAD:
        return LOCALIDAD[t.upper()]
    t = c.capital(t) if t.isupper() else t
    return re.sub(r" (De|Del|La|Las|Los|Y) ", lambda m: m.group(0).lower(), t)


def filas_valencia(ruta):
    """Una entrada por expediente: (nombre tal cual, instalaciones tal cual)."""
    filas = []
    with pdfplumber.open(ruta) as pdf:
        for pagina in pdf.pages:
            for tabla in pagina.extract_tables():
                filas += [[(x or "").replace("\n", " ").strip() for x in f] for f in tabla]
    entradas, actual = [], None
    for f in filas:
        i_cert = next((i for i, x in enumerate(f) if re.fullmatch(CERT, x)), None)
        if i_cert is not None and re.fullmatch(r"DOV-\d+", f[0]):
            actual = {"i": i_cert, "nombre": [x for x in f[1:i_cert] if x], "inst": []}
            entradas.append(actual)
        elif actual and len(f) > actual["i"] and not f[0].startswith("EXPTE") and (f[0] == "" or re.fullmatch(r"DOV-\d+", f[0])):
            actual["nombre"] += [x for x in f[1:actual["i"]] if x]
            if f[-1]:
                actual["inst"].append(f[-1])
        else:
            actual = None
    return [(" ".join(e["nombre"]), " ".join(e["inst"])) for e in entradas]


def arreglar(t):
    """Retoques de grafía tras pasar de mayúsculas a tipo título."""
    t = re.sub(r" I ", " i ", t)
    t = re.sub(r"\bD'(?=[A-Z])", "d'", t)
    return re.sub(r"\b(SAT \d+) Cv\b", r"\1 CV", t)


def partir_nombre(t):
    """→ (nombre comercial, razón social o None, es_persona)."""
    t = re.sub(r"\s+", " ", t).strip()
    doble = re.fullmatch(r"(.+?) \1", t)  # el PDF repite el nombre cuando la celda se parte entre dos filas
    if doble:
        t = doble.group(1)
    sat = re.match(r"(SAT \d+ CV) (BODEGAS .+)$", t)
    if sat:
        return arreglar(c.capital(sat.group(2))), f"{sat.group(1)} {arreglar(c.capital(sat.group(2)))}", False
    srl = re.search(r",?\s+S\.R\.L\.?$", t)
    if srl:
        return arreglar(c.capital(t[: srl.start()])), arreglar(c.capital(t[: srl.start()])) + ", S.R.L.", False
    coop = re.search(r",?\s*COOP\.?\s?V\.?$", t)
    if coop:
        return c.capital(t[: coop.start()]), c.capital(t[: coop.start()]) + ", Coop. V.", False
    partes = [p.strip() for p in re.split(r"\s*-\s+|\s+-\s*", t) if p.strip()]
    if len(partes) == 2:
        a, b = partes
        if re.search(c.LEGAL, " " + b, flags=re.I):  # «Marca - Sociedad, S.L.»
            return c.capital(a), c.capital(b), False
        persona = c._nombre_completo(c.capital(a))
        return c.capital(b), None if persona else c.capital(a), False
    nombre, razon = c.nombre_y_razon(c.capital(t))
    return nombre, razon, razon is None and (c._nombre_completo(nombre) or not re.search(c.SOCIEDAD_O_BODEGA, nombre, flags=re.I))


def valencia(F, carpeta):
    F.quitar("valencia", MARCA_V)
    cuenta, fuera = {"nueva": 0, "suma": 0, "ya": 0}, []
    for bruto, inst in filas_valencia(Path(carpeta) / "valencia.pdf"):
        nombre, razon, persona = partir_nombre(bruto)
        nombre, razon = arreglar(nombre), arreglar(razon) if razon else None
        m = re.search(rf"-\s*([{MAYUS}][{MAYUS}' ]{{2,}}?)\s*(?=y\b|//|$)", inst)
        lugar = m.group(1).strip() if m else inst.rsplit(" - ", 1)[-1].strip()
        if persona or lugar.upper() in FUERA:
            fuera.append(bruto)
            continue
        muni = localidad(lugar)
        b = c._ficha_simple("valencia", nombre, muni, PROVINCIA_V.get(muni, "Valencia"), URL_V, ccaa="Comunitat Valenciana",
                            que=f"{MARCA_V}, de 23.11.2026; da la localidad de la instalación" + ("; tiene más de una instalación y se toma la primera" if re.search(r" y |//", inst) else ""))
        b["nombre"] = nombre
        b.pop("razon_social", None)
        if razon and razon != nombre:
            b["razon_social"] = razon
        b = {k: b[k] for k in ["id", "nombre", "razon_social", "zonas", "municipio", "provincia", "ccaa", "detalle", "verificado", "fuentes"] if k in b}
        cuenta[F.poner("comunitat-valenciana.json", b)] += 1
    print(f"valencia: {cuenta['nueva']} nuevas, {cuenta['suma']} ya con ficha a las que se añade la zona, {cuenta['ya']} ya estaban; no cargadas {len(fuera)}: {fuera}")


def granada(F, carpeta):
    F.quitar("granada", MARCA_G)
    cuenta = {"nueva": 0, "suma": 0, "ya": 0}
    for ruta in sorted(glob.glob(str(Path(carpeta) / "gr" / "*.html"))):
        s = Path(ruta).read_text(encoding="utf-8", errors="replace")
        cuerpo = re.search(r"<main.*?</main>", s, flags=re.S).group(0)
        sitio = re.search(r'<a[^>]+href="([^"]+)"[^>]*>(?:\s|<[^>]+>)*Sitio web', cuerpo)
        t = html.unescape(re.sub(r"<[^>]+>", "\n", re.sub(r"<(script|style)[^>]*>.*?</\1>", "", cuerpo, flags=re.S)))
        lineas = [x.strip() for x in t.split("\n") if x.strip() and x.strip() != "​"]
        i_user, i_loc, i_mail = lineas.index("User"), lineas.index("Location"), lineas.index("Mail")
        rotulo = " ".join(lineas[i_user + 1:i_loc])
        nombre = lineas[i_user - 1] if lineas[i_user - 1] != "Bodegas DO Granada" else c.capital(re.sub(r"^BODEGAS\s+", "", rotulo))
        senas = " ".join(lineas[i_loc + 1:i_mail])
        m = re.search(r"\b18\d{3}\b[ ,]*([^,.]+)", senas)
        slug_pagina = Path(ruta).stem
        b = c._ficha_simple("granada", nombre, localidad(m.group(1)), "Granada", f"https://www.dopvinosdegranada.es/{slug_pagina}", ccaa="Andalucía",
                            sitio=c.web(sitio.group(1)) if sitio and "dopvinosdegranada" not in sitio.group(1) else None,
                            que=f"{MARCA_G}; da la localidad y la web")
        cuenta[F.poner("andalucia.json", b)] += 1
    print(f"granada: {cuenta['nueva']} nuevas, {cuenta['suma']} ya con ficha a las que se añade la zona, {cuenta['ya']} ya estaban")


if __name__ == "__main__":
    F = Fichas()
    valencia(F, sys.argv[1])
    granada(F, sys.argv[1])
    F.guardar()
