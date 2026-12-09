"""Bodegas de zonas que no tenían ninguna, desde el directorio de su Consejo Regulador.

Uso: python3 -I scripts/ingesta/directorios_web.py <carpeta>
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


if __name__ == "__main__":
    F = Fichas()
    carpeta = Path(sys.argv[1])
    de_webs(F, carpeta)
    alicante(F, carpeta)
    F.guardar()
