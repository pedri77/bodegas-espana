"""Vinos de la DO Navarra, desde la ficha de cada vino en navarrawine.com (las URL salen de su sitemap vinos-sitemap*.xml).

Uso: python3 -I scripts/ingesta/vinos_navarra.py <carpeta con las fichas .html> [--fecha AAAA-MM-DD]
De cada ficha se toma el nombre, «Tipo de vino», «Variedades de uva» y la bodega enlazada. No se copian notas de cata ni fotos.
El sitio responde despacio; se carga lo que haya descargado en la carpeta y se puede repetir cuando haya más.
"""
import datetime, html, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug
import consejos as c

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
UVAS = {"viura": "macabeo", "garnacha": "garnacha-tinta", "garnacha roya": "garnacha-roja", "moscatel": "moscatel-de-grano-menudo", "moscatel de grano menudo": "moscatel-de-grano-menudo",
        "mazuelo": "mazuela", "malvasía": "malvasia-riojana", "tempranillo blanco": "tempranillo-blanco", "cabernet": "cabernet-sauvignon"}


def tipo_y_crianza(t):
    x = t.lower()
    tipo = "espumoso" if "espumoso" in x else "dulce" if re.search(r"dulce|moscatel|vendimia tard", x) else "rosado" if "rosado" in x else "blanco" if "blanco" in x else "tinto" if "tinto" in x else None
    crianza = "gran-reserva" if "gran reserva" in x else "reserva" if "reserva" in x else "crianza" if "crianza" in x else "roble" if "roble" in x else "otra" if "barrica" in x else "sin-mencion"
    return tipo, crianza


def main():
    carpeta = Path(sys.argv[1])
    esquema = json.loads(Path("schema/bodegas.schema.v5.json").read_text(encoding="utf-8"))
    crianzas = set(esquema["$defs"]["vino"]["properties"]["crianza"].get("enum", []))
    variedades = {v["id"] for v in json.loads(Path("data/variedades.json").read_text(encoding="utf-8"))}
    bodegas = {f["url"].rstrip("/"): b["id"] for b in json.loads(Path("data/bodegas/navarra.json").read_text(encoding="utf-8")) for f in b["fuentes"] if "/bodegas/" in f["url"]}
    ids = {b["id"] for b in json.loads(Path("data/bodegas/navarra.json").read_text(encoding="utf-8"))}
    vinos, sin_bodega, sin_tipo, sin_uva = {}, 0, [], set()
    for ruta in sorted(carpeta.glob("*.html")):
        s = ruta.read_text(encoding="utf-8", errors="replace")
        t = re.search(r"<title>(.*?)</title>", s, flags=re.S)
        if not t or "D.O.Navarra" not in t.group(1):
            continue
        nombre = html.unescape(t.group(1)).split(" - D.O.Navarra")[0].strip()
        x = re.sub(r"<(script|style|nav|header|footer)[^>]*>.*?</\1>", "", s, flags=re.S)
        x = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>', r"\n[[\1]]\n", x)
        L = [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", x)).split("\n") if l.strip()]
        ver = next((n for n, l in enumerate(L) if l == "VER BODEGA"), None)
        enlace = L[ver - 1][2:-2].rstrip("/") if ver and L[ver - 1].startswith("[[") else ""
        por_id = "navarra-" + enlace.split("/")[-1]  # bodegas cargadas desde el listado general: su id coincide con el de la ficha
        bodega = bodegas.get(enlace) or (por_id if enlace and por_id in ids else None)
        if not bodega:
            sin_bodega += 1
            continue
        campo = lambda rotulo: next((L[n + 1] for n, l in enumerate(L[:-1]) if l.startswith(rotulo)), "")
        tipo, crianza = tipo_y_crianza(campo("Tipo de vino"))
        if not tipo:
            tipo, crianza = tipo_y_crianza(nombre)
        if not tipo:
            sin_tipo.append(nombre)
            continue
        uvas = []
        for u in filter(None, re.split(r"\s*,\s*|\s+y\s+|\s*/\s*", campo("Variedades de uva"))):
            u = re.sub(r"\s*\d+\s*%|\(.*?\)", "", u).strip(" .").lower()
            k = UVAS.get(u, slug(u))
            uvas.append(k) if k in variedades else sin_uva.add(u)
        nombre = c.capital(nombre) if nombre.isupper() else nombre[0].upper() + nombre[1:]
        v = {"id": f"{bodega}--{slug(nombre)}"[:120].rstrip("-"), "bodega": bodega, "nombre": nombre, "zona": "navarra", "figura": "DO", "tipo": tipo,
             "crianza": crianza if not crianzas or crianza in crianzas else "otra", "variedades": [{"variedad": u} for u in dict.fromkeys(uvas)], "premios": [], "puntuaciones": [],
             "verificado": True, "fuentes": [{"url": f"https://navarrawine.com/vinos/{ruta.stem}/", "fecha": FECHA, "que": "ficha de vino del Consejo Regulador: tipo y variedades"}]}
        vinos.setdefault(v["id"], v)
    Path("data/vinos/navarra.json").write_text(json.dumps(list(vinos.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"navarra.json: {len(vinos)} vinos de {len({v['bodega'] for v in vinos.values()})} bodegas; sin bodega enlazada {sin_bodega}; sin tipo {sin_tipo}; uvas sin identificar {sorted(sin_uva)}")


if __name__ == "__main__":
    main()
