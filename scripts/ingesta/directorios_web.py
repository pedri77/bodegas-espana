"""Bodegas de zonas que no tenían ninguna, desde el directorio de su Consejo Regulador.

Uso: python3 -I scripts/ingesta/directorios_web.py <carpeta>              (Abona, Alella, Alicante, Costers, Júcar, Güímar, Orotava)
     python3 -I scripts/ingesta/directorios_web.py <carpeta> --canarias   (Islas Canarias, Tacoronte-Acentejo, La Palma)
  <carpeta>/pags.json        ← {zona_corta: [[url de la ficha de la bodega, fichero html descargado], …]}
  <carpeta>/b/*.html         ← ficha de cada bodega en la web del Consejo
  <carpeta>/l/alicante.txt   ← «Bodegas certificadas DO Alicante», PDF de octubre de 2026 (pdftotext -layout)

Zonas: Abona, Alella, Alicante, Costers del Segre, Ribera del Júcar, Valle de Güímar y Valle de la Orotava.
Reglas de siempre: sin teléfonos ni correos; los titulares que son personas no se cargan salvo que la fuente dé un nombre
comercial (y entonces sin razón social ni dirección); la dirección solo si el titular es una sociedad, cooperativa o fundación.
De las webs solo se toma el nombre (título de la página) y, si aparece, el código postal con su localidad; no se copian textos.
No cargadas por respeto a su robots.txt o por no responder: La Gomera (solo admite a Google y Bing) e Ycoden-Daute-Isora.
"""
import html, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from listas import Fichas

MARCA = "directorio de bodegas del Consejo Regulador (directorios_web.py)"
ZONAS = {  # zona_corta: (id de zona, fichero, ccaa, provincia, separadores del título)
    "abona": ("abona", "canarias.json", "Canarias", "Santa Cruz de Tenerife"),
    "guimar": ("valle-de-guimar", "canarias.json", "Canarias", "Santa Cruz de Tenerife"),
    "orotava": ("valle-de-la-orotava", "canarias.json", "Canarias", "Santa Cruz de Tenerife"),
    "alella": ("alella", "cataluna.json", "Cataluña", "Barcelona"),
    "costers": ("costers-del-segre", "cataluna.json", "Cataluña", "Lleida"),
    "ribera-del-jucar": ("ribera-del-jucar", "castilla-la-mancha.json", "Castilla-La Mancha", "Cuenca"),
}
# Titulares que son personas y a las que el directorio no da nombre comercial (leído a mano)
PERSONAS = {"Pedro Julián Rivero Oval", "Amelia Olimpia Marrero Abreu", "Tomás Frías González", "Bodega Juan Francisco Fariña Pérez"}
CP = re.compile(r"\b((?:0[1-9]|[1-4]\d|5[0-2])\d{3})[ ,.\-–]+([A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑáéíóúñàèòüç'’ \-]{2,35}?)(?=[,.(]| Tel| T\.|\s{2}| –| -|$| España| Lleida| Santa| Barcelona| Tenerife| Cuenca)")


def nombre_de(titulo):
    t = re.sub(r"\s+", " ", html.unescape(titulo)).strip()
    t = re.split(r"\s+[–|]\s+|\s*-\s+(?=Vinos Valle|Consejo|Denominación|DO ALELLA)|\s+-\s+", t)
    partes = [p.strip() for p in t if p.strip()]
    # «Bodega Calius - Cándido Hernández Pío - Vinos…»: la última parte es el sitio; si la segunda es una persona, sobra
    partes = partes[:-1] if len(partes) > 1 else partes
    n = partes[0]
    n = re.sub(r"^Bodega (Bodega )", r"\1", n)
    return c.capital(n) if n.isupper() else n


def de_webs(F, carpeta):
    pags = json.loads((carpeta / "pags.json").read_text(encoding="utf-8"))
    for corta, (zona, fichero, ccaa, provincia) in ZONAS.items():
        F.quitar(zona, MARCA)
        cuenta, fuera, vistos = {"nueva": 0, "suma": 0, "ya": 0}, [], set()
        for url, f in pags[corta]:
            ruta = carpeta / f
            if not ruta.exists():
                continue
            s = ruta.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"<title>(.*?)</title>", s, flags=re.S)
            if not m or not m.group(1).strip() or url.rstrip("/").endswith(("feed", "wp-json")):
                continue
            nombre = nombre_de(m.group(1))
            sin_forma, razon = c.nombre_y_razon(nombre)
            if nombre in vistos:
                continue
            vistos.add(nombre)
            if not razon and (c._nombre_completo(re.sub(r'^Bodegas? ', '', nombre)) or nombre in PERSONAS):
                fuera.append(nombre)
                continue
            t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)[^>]*>.*?</\1>", "", s, flags=re.S))))
            cp = CP.search(t)
            muni = cp.group(2).strip() if cp else None
            muni = c.capital(muni) if muni and muni.isupper() else muni
            b = c._ficha_simple(zona, sin_forma, muni, provincia, url, ccaa=ccaa,
                                que=f"{MARCA}; da el nombre" + (" y la localidad" if cp else ""))
            b["nombre"] = sin_forma
            if razon:
                b["razon_social"] = razon
            b = {k: v for k, v in b.items() if v is not None}
            cuenta[F.poner(fichero, b)] += 1
        print(f"{zona}: {cuenta['nueva']} nuevas, {cuenta['suma']} con ficha a las que se añade la zona, {cuenta['ya']} ya estaban; no cargadas {fuera}")


URL_ALICANTE = "https://vinosalicantedop.org/wp-content/uploads/2026/10/BDD-Bodegas-certificadas-DO-ALICANTE-OCTUBRE-2026.pdf"
PROV = {"03": "Alicante", "46": "Valencia", "12": "Castellón"}
MARCA_A = "listado de bodegas certificadas del Consejo Regulador, octubre de 2026 (directorios_web.py)"
ENTIDAD = r"\b(S\.?\s?L\.?U?|S\.?\s?A|S\.?R\.?L|COOP|FUNDACI[OÓ]N|ASOCIACI[OÓ]N|SOCIEDAD)\b\.?"


def alicante(F, carpeta):
    F.quitar("alicante", MARCA_A)
    cuenta, fuera, vistos = {"nueva": 0, "suma": 0, "ya": 0}, [], set()
    for l in (carpeta / "l" / "alicante.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(\S.*?)\s{2,}(.*?)\s+(\d{5})\s{2,}(\S.*?)(?:\s{2,}.*)?$", l)
        if not m or l.startswith(("WINERY", "CERTIFICATED")) or l in vistos:
            continue
        vistos.add(l)
        titular, resto, cp, ciudad = m.group(1).strip(), m.group(2), m.group(3), m.group(4).strip()
        cols = [x.strip() for x in re.split(r"\s{2,}", resto) if x.strip() and not re.fullmatch(r"\d{9}", x.strip())]
        marca, calle = (cols[0], cols[1]) if len(cols) >= 2 else (None, cols[0] if cols else None)
        if cp[:2] not in PROV:
            fuera.append(f"{titular} (sede en otra comunidad)")
            continue
        sociedad = bool(re.search(ENTIDAD, titular, flags=re.I)) or titular.upper().startswith(("BOD.", "BODEGA"))
        if not sociedad and not marca:
            fuera.append(titular)
            continue
        nombre = c.capital(marca or titular)
        b = c._ficha_simple("alicante", nombre, c.capital(ciudad), PROV[cp[:2]], URL_ALICANTE, ccaa="Comunitat Valenciana",
                            calle=calle if sociedad else None, cp=cp if sociedad else None,
                            que=f"{MARCA_A}; da titular, marca comercial y " + ("dirección" if sociedad else "localidad"))
        b["nombre"] = nombre
        b.pop("razon_social", None)
        if sociedad and c.capital(titular) != nombre:
            b["razon_social"] = c.capital(titular)
        b = {k: v for k, v in b.items() if v is not None}
        cuenta[F.poner("comunitat-valenciana.json", b)] += 1
    print(f"alicante: {cuenta['nueva']} nuevas, {cuenta['suma']} con ficha a las que se añade la zona, {cuenta['ya']} ya estaban; no cargadas {fuera}")


if __name__ == "__main__" and "--canarias" not in sys.argv:
    F = Fichas()
    carpeta = Path(sys.argv[1])
    de_webs(F, carpeta)
    alicante(F, carpeta)
    F.guardar()


# --- Canarias: Islas Canarias, Tacoronte-Acentejo y La Palma (una sola página por Consejo) -------------------------------
# <carpeta>/l/islas-canarias.html ← https://www.canarywine.com/es/bodegas/ (solo seis bodegas llevan ficha con nombre; el resto son logotipos)
# <carpeta>/l/tacoronte.html      ← http://tacovin.com/vinos/bodegas/
# <carpeta>/l/la-palma.html       ← https://www.vinoslapalma.com/bodegas/nuestras-bodegas.html (dice si la bodega recibe visitas)
ISLAS = "Tenerife|Gran Canaria|La Palma|Lanzarote|El Hierro|La Gomera|Fuerteventura"
PROV_ISLA = {"Tenerife": "Santa Cruz de Tenerife", "La Palma": "Santa Cruz de Tenerife", "El Hierro": "Santa Cruz de Tenerife",
             "La Gomera": "Santa Cruz de Tenerife", "Gran Canaria": "Las Palmas", "Lanzarote": "Las Palmas", "Fuerteventura": "Las Palmas"}
REDES = r"facebook|instagram|google|twitter|youtube|transparencia\.|@"


def lineas_con_enlaces(ruta):
    s = ruta.read_text(encoding="utf-8", errors="replace")
    x = re.sub(r"<(script|style|nav|header|footer)[^>]*>.*?</\1>", "", s, flags=re.S)
    x = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>', r"\n[[\1]]\n", x)
    return [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", x)).split("\n") if l.strip()]


def _poner(F, zona, nombre, municipio, url, que, razon=None, calle=None, cp=None, sitio=None, visitas=None):
    b = c._ficha_simple(zona, nombre, municipio, "Santa Cruz de Tenerife", url, ccaa="Canarias", calle=calle, cp=cp,
                        sitio=c.web(sitio) if sitio and not re.search(REDES, sitio) else None, que=que)
    b["nombre"] = re.sub(r"\b(Viña|Bodegas?|Llano) (el|la|los|las) ", lambda m: f"{m.group(1)} {m.group(2).capitalize()} ", nombre)
    b.pop("razon_social", None)
    if razon and razon != nombre:
        b["razon_social"] = razon
    if b.get("municipio"):  # capital() baja el artículo de «La Palma» y «La Laguna»
        b["municipio"] = re.sub(r" de la (Palma|Laguna)\b", r" de La \1", b["municipio"])
    if visitas:
        b["visitas"] = True
    return F.poner("canarias.json", {k: v for k, v in b.items() if v is not None})


def islas_canarias(F, carpeta):
    url, zona = "https://www.canarywine.com/es/bodegas/", "islas-canarias"
    marca = "directorio de bodegas del Consejo Regulador (directorios_web.py, islas_canarias)"
    F.quitar(zona, marca)
    L, cuenta, i = lineas_con_enlaces(carpeta / "l" / "islas-canarias.html"), {"nueva": 0, "suma": 0, "ya": 0}, 0
    while i < len(L):
        m = re.match(rf"^(.+?)\s*\(({ISLAS})\)$", L[i])
        if m and i + 1 < len(L) and L[i + 1].isupper():
            blo = []
            j = i + 1
            while j < len(L) and L[j] != "Visitar Web" and j < i + 12:
                blo.append(L[j])
                j += 1
            sitio = next((x[2:-2].strip().replace("%20", "") for x in blo if x.startswith("[[http")), None)
            loc = next((k for k in (re.match(rf"^(\d{{5}})?,?\s*(.+?)\s*\(({ISLAS})\)", x) for x in blo[1:]) if k), None)
            # nombres comerciales de bodega: sin razón social ni forma jurídica en la fuente, así que solo localidad y web
            cuenta[_poner(F, zona, m.group(1), loc.group(2) if loc else None, url, f"{marca}; da nombre, localidad y web", sitio=sitio)] += 1
            i = j
        i += 1
    print(f"{zona}: {cuenta}")


def tacoronte(F, carpeta):
    url, zona = "http://tacovin.com/vinos/bodegas/", "tacoronte-acentejo"
    marca = "directorio de bodegas del Consejo Regulador (directorios_web.py, tacoronte)"
    F.quitar(zona, marca)
    L, cuenta, fuera = lineas_con_enlaces(carpeta / "l" / "tacoronte.html"), {"nueva": 0, "suma": 0, "ya": 0}, []
    for i, l in enumerate(L):
        if l != "MARCA":
            continue
        k, sitio = i - 1, None
        if L[k].startswith("[[http"):
            sitio, k = L[k][2:-2], k - 1
        bruto = L[k]
        nombre, razon = c.nombre_y_razon(c.capital(bruto))
        if not razon and (c._nombre_completo(nombre) or bruto in ("CÁNDIDO HERNÁNDEZ PIO",)):  # titulares que son personas
            fuera.append(bruto)
            continue
        d = next((x[10:].strip() for x in L[i:i + 14] if x.startswith("Dirección:")), "")
        d = d.split("|")[0]
        m = re.search(r"([^.,–\-\d]+?)\s*[.,–\-]?\s*38\d{3}\.?\s*$", d) or re.search(r"38\d{3},?\s*([^.,\d]+)\.?\s*$", d)
        muni = m.group(1).strip() if m else None
        muni = {"La Laguna": "San Cristóbal de La Laguna"}.get(muni, muni)
        nombre = nombre if re.search(r"bodega|viña|winery|hacienda", nombre, flags=re.I) else f"Bodega {nombre}"
        cuenta[_poner(F, zona, nombre, muni, url, f"{marca}; da nombre, localidad" + (" y web" if sitio else ""), razon=f"Bodegas {razon}" if razon and not re.search(r"bodega", razon, flags=re.I) else razon, sitio=sitio)] += 1
    print(f"{zona}: {cuenta}; no cargadas {fuera}")


def la_palma(F, carpeta):
    url, zona = "https://www.vinoslapalma.com/bodegas/nuestras-bodegas.html", "la-palma"
    marca = "directorio de bodegas del Consejo Regulador (directorios_web.py, la_palma)"
    F.quitar(zona, marca)
    L, cuenta, fuera = lineas_con_enlaces(carpeta / "l" / "la-palma.html"), {"nueva": 0, "suma": 0, "ya": 0}, []
    idx = [i for i, l in enumerate(L) if l in ("Marca:", "Marcas:")]
    for n, i in enumerate(idx):
        k = i - 1
        while L[k] == "TE LO LLEVAMOS A CASA" or L[k].startswith("[["):
            k -= 1
        titular = L[k]
        blo = L[i + 1: idx[n + 1] - 1 if n + 1 < len(idx) else i + 40]
        cpi = next((j for j, x in enumerate(blo) if re.search(r"\b38\d{3}\b", x)), None)
        marcas = [x for x in blo[: (cpi - 1) if cpi else 3] if x.isupper() and x != "TE LO LLEVAMOS A CASA"]
        sitio = next((x[2:-2] for x in blo if x.startswith("[[http") and not re.search(REDES, x)), None)
        visitas = any(x.startswith("Visitas") for x in blo)
        muni = re.sub(r"\b38\d{3}\b|Los Canarios", "", blo[cpi]).strip(" –-.") if cpi is not None else None
        sociedad = bool(re.search(r"S\.?L\.?|S\.?A\.?T\.?|COOP", titular))
        if sociedad:
            nombre = c.capital(re.split(r"\s*/\s*| Y ", marcas[0])[0]) if marcas and "LLANOVID" in titular else c.nombre_y_razon(c.capital(titular))[0]
            nombre = "Bodegas Teneguía" if "LLANOVID" in titular else nombre  # su web es bodegasteneguia.com
            r = _poner(F, zona, nombre, muni, url, f"{marca}; da titular, marcas, dirección" + (" y visitas" if visitas else ""), razon=c.capital(titular),
                       calle=blo[cpi - 1] if cpi else None, cp=re.search(r"38\d{3}", blo[cpi]).group(0) if cpi is not None else None, sitio=sitio, visitas=visitas)
        elif marcas:  # titular persona con marca comercial: la marca, sin dirección
            r = _poner(F, zona, c.capital(re.split(r"\s*/\s*", marcas[0])[0]), muni, url, f"{marca}; da marca comercial y localidad", sitio=sitio, visitas=visitas)
        else:
            fuera.append(titular)
            continue
        cuenta[r] += 1
    print(f"{zona}: {cuenta}; no cargadas {fuera}")


if __name__ == "__main__" and "--canarias" in sys.argv:
    F = Fichas()
    carpeta = Path(sys.argv[1])
    islas_canarias(F, carpeta)
    tacoronte(F, carpeta)
    la_palma(F, carpeta)
    F.guardar()
