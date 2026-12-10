"""Bodegas de los vinos de calidad de las Illes Balears, desde el directorio oficial del Govern (illesbalearsqualitat.es, IQUA).

Uso: python3 -I scripts/ingesta/baleares_iqua.py <carpeta con las fichas de empresa .html> [--fecha AAAA-MM-DD]
Cada producto (http://www.illesbalearsqualitat.es/iquafront/producte/<id>) enlaza sus empresas, y la ficha de cada empresa dice a qué
denominaciones pertenece, su dirección y su web. Cubre los vinos de la tierra Mallorca, Illes Balears, Ibiza, Formentera, Isla de Menorca y
Serra de Tramuntana-Costa Nord, y las DO Binissalem y Pla i Llevant. Se toma el nombre comercial, el municipio y la web; la dirección
solo cuando la ficha anuncia horario de visitas. Sin teléfono ni correo.
"""
import html, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from listas import Fichas

PRODUCTO = {"28080": "mallorca", "330": "illes-balears", "353": "ibiza", "358": "isla-de-menorca", "367": "serra-de-tramuntana-costa-nord", "627": "formentera", "340": "binissalem", "359": "pla-i-llevant"}
BASE = "http://www.illesbalearsqualitat.es/iquafront/"
MARCA = "directorio oficial de empresas del Govern de les Illes Balears (baleares_iqua.py)"
MENOR = {"de", "del", "la", "les", "el", "els", "i", "y", "d'en", "des", "sa", "ses", "en", "na", "es"}


def titulo(s):
    if not s.isupper():
        return s
    p = [w if (i and w in MENOR) else re.sub(r"(^|[\s'’\-])(\w)", lambda m: m.group(1) + m.group(2).upper(), w) for i, w in enumerate(s.lower().split())]
    return " ".join(p).replace("D'e", "d'E").replace("L'a", "l'A") if False else " ".join(p)


def leer(ruta):
    s = ruta.read_text(encoding="utf-8", errors="replace")
    x = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", s, flags=re.S)
    x = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>', r"\n[[\1]]\n", x)
    L = [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", x)).split("\n") if l.strip()]
    if "Datos de contacto" not in L:
        return None
    i = L.index("Datos de contacto")
    nombre = NOMBRES.get(ruta.stem, "")
    fin = L.index("Denominaciones") if "Denominaciones" in L else len(L)
    bloque = L[i + 1:fin]
    dire = next((l for l in bloque if re.search(r"\b07\d{3}\b", l)), None)
    web = next((l[2:-2] for l in bloque if l.startswith("[[http")), None)
    zonas = [PRODUCTO[m] for m in re.findall(r"\[\[/iquafront/producte/(\d+)", "\n".join(L[fin:fin + 30])) if m in PRODUCTO]
    municipio = calle = cp = None
    if dire:
        m = re.search(r"^(.*?)[,.\-·\s(]*\b(07\d{3})\b[\s,.\-)]*(.*)$", dire)
        calle, cp, municipio = m.group(1).replace("\xa0", " ").strip(" ,.-("), m.group(2), re.sub(r"\s*[\(\-,/].*$", "", m.group(3)).strip(" .")
        if not municipio and "," in calle and re.fullmatch(r"[A-ZÀ-Ú][\w'’ .]+", calle.rsplit(",", 1)[1].strip()) and not re.search(r"\d|s/n", calle.rsplit(",", 1)[1]):
            calle, municipio = [x.strip() for x in calle.rsplit(",", 1)]
        municipio = re.sub(r"^Sta\.? ", "Santa ", municipio) or None
    nombre = re.sub(r",?\s+(s\.?a\.?t\.?|s\.?l\.?u?\.?|s\.?a\.?)$", "", re.sub(r"\s+", " ", nombre), flags=re.I)
    nombre = re.sub(r"'([NS])\b", lambda m: "'" + m.group(1).lower(), titulo(nombre))
    m = re.search(r"\((.+)\)$", nombre)  # titular con nombre de persona y la marca entre paréntesis: se usa la marca
    if m:
        nombre = titulo(m.group(1).upper())
    if municipio:
        municipio = re.sub(r"\s{2,}.*$", "", municipio).replace("Sta.Eugenia", "Santa Eugènia")
    return {"nombre": nombre, "calle": calle, "cp": cp, "municipio": titulo(municipio) if municipio else None,
            "web": re.sub(r"^http://https?://", "https://", web) if web else None, "visitas": "Horario" in bloque, "zonas": list(dict.fromkeys(zonas))}


NOMBRES = {}
# Titulares con nombre de persona y sin nombre comercial en el directorio: no se cargan.
PERSONAS = {"Crispin Mariano Vadell", "Joan Gutierrez Cantallops"}


def main():
    # El nombre comercial sale del listado de cada producto (carpeta hermana «p»), que enlaza la ficha de la empresa.
    for r in (Path(sys.argv[1]).parent / "p").glob("*.html"):
        for m in re.finditer(r'href="/iquafront/empresa/(\d+)/\d+[^"]*"[^>]*>(.*?)</a>', r.read_text(encoding="utf-8", errors="replace"), flags=re.S):
            t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", m.group(2)))).strip()
            if t:
                NOMBRES.setdefault(m.group(1), t)
    F = Fichas()
    for z in PRODUCTO.values():
        F.quitar(z, MARCA)
    cuenta, por_zona, raras = {"nueva": 0, "suma": 0, "ya": 0}, {}, []
    for ruta in sorted(Path(sys.argv[1]).glob("*.html"), key=lambda r: int(r.stem)):
        e = leer(ruta)
        if e and e["nombre"] in PERSONAS:
            continue
        if not e or not e["zonas"] or len(e["nombre"]) < 2:
            raras.append(ruta.stem)
            continue
        url = f"{BASE}empresa/{ruta.stem}/28080"
        con_dir = e["visitas"] and e["calle"] and len(e["calle"]) > 4
        for n, z in enumerate(e["zonas"]):
            b = c._ficha_simple(z, e["nombre"], e["municipio"], "Illes Balears", url, calle=e["calle"] if con_dir else None, cp=e["cp"] if con_dir else None, ccaa="Illes Balears",
                                que=MARCA + "; da municipio, web y denominaciones" + (", y anuncia visitas" if e["visitas"] else ""))
            b["nombre"] = e["nombre"]
            b.pop("razon_social", None)
            if con_dir:
                b["direccion"] = f"{e['calle']}, {e['cp']} {e['municipio']}"
            if e["web"] and re.match(r"https?://[\w.-]+\.\w+", e["web"]):
                b["web"] = e["web"]
            r = F.poner("illes-balears.json", {k: v for k, v in b.items() if v is not None})
            if n == 0:
                cuenta[r] += 1
            por_zona[z] = por_zona.get(z, 0) + 1
    F.guardar()
    print(cuenta, por_zona, "sin leer:", raras)


if __name__ == "__main__":
    main()
