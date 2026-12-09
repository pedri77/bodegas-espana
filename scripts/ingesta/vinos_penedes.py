"""Vinos de la DO Penedès, desde el buscador de vinos de su Consejo Regulador (dopenedes.cat/vins/).

Uso: python3 -I scripts/ingesta/vinos_penedes.py <carpeta> [--fecha AAAA-MM-DD]
  <carpeta>/{blanc,rosat,negre,dolc,escumos-blanc,escumos-rosat}.json ← respuesta del propio buscador público para cada tipo de vino:
      curl --data-urlencode "action=dopenedes_get_wines_new" --data-urlencode "types[]=Blanc" -d "search=&cellar=&variety=" \
           https://dopenedes.cat/wp-admin/admin-ajax.php
  Son seis peticiones, las mismas que hace la página al pulsar cada filtro; el robots.txt del sitio no las excluye.

Se toma el nombre del vino, su bodega, el tipo (el del filtro) y las uvas. No se copian fotos de botella ni notas de cata.
Solo se cargan los vinos cuya bodega ya tiene ficha en Penedès; las que el buscador nombra y no la tienen se listan al final.
"""
import datetime, html, json, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
TIPOS = {"negre": "tinto", "blanc": "blanco", "rosat": "rosado", "dolc": "dulce", "escumos-blanc": "espumoso", "escumos-rosat": "espumoso"}
UVAS = {"xarel·lo": "xarello", "ull de llebre": "tempranillo", "macabeu": "macabeo", "garnatxa negra": "garnacha-tinta", "garnatxa blanca": "garnacha-blanca",
        "samso": "mazuela", "malvasia de sitges": "malvasia-aromatica", "xarel·lo vermell": "xarello-rosado", "muscat de frontignan": "moscatel-de-grano-menudo",
        "moscatell de gra petit": "moscatel-de-grano-menudo", "moscatell d'alexandria": "moscatel-de-alejandria", "chenin": "agudelo", "montonega": "parellada", "sumoll": "sumoll-tinto"}


def clave(t):
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    t = re.sub(r"\b(s\.?l\.?u?|s\.?a\.?|sccl|sat|celler|cellers|caves|cavas|bodegas?|vins|vinyes|i|de|del|la|el|les|els)\b\.?", " ", t)
    return re.sub(r"[^a-z0-9]", "", t)


def main():
    carpeta = Path(sys.argv[1])
    variedades = {v["id"] for v in json.loads(Path("data/variedades.json").read_text(encoding="utf-8"))}
    bodegas = {}
    for f in ("cataluna.json", "cava.json"):
        for b in json.loads((Path("data/bodegas") / f).read_text(encoding="utf-8")):
            if "penedes" in b["zonas"]:
                for x in [b["nombre"], b.get("razon_social") or "", *(b.get("marcas") or [])]:
                    if x:
                        bodegas.setdefault(clave(x), b["id"])
    limpio = lambda t: re.sub(r"\s+", " ", html.unescape(t)).strip()
    vinos, sin_bodega, sin_uva = {}, {}, set()
    for corto, tipo in TIPOS.items():
        h = json.loads((carpeta / f"{corto}.json").read_text(encoding="utf-8"))["data"]["html"]
        for m in re.finditer(r'href="([^"]+)">\s*<div class="wine-inner">\s*<h4>(.*?)</h4>.*?class="body-font-2 cellar">(.*?)</div>\s*<div class="varieties small-1">(.*?)</div>', h, flags=re.S):
            url, nombre, celler, uvas_txt = m.group(1), limpio(m.group(2)), limpio(m.group(3)), limpio(m.group(4))
            bodega = bodegas.get(clave(celler))
            if not bodega:
                sin_bodega[celler] = sin_bodega.get(celler, 0) + 1
                continue
            uvas = []
            for u in filter(None, re.split(r"\s*,\s*|\s*/\s*", uvas_txt)):
                k = UVAS.get(u.lower(), slug(u))
                uvas.append(k) if k in variedades else sin_uva.add(u)
            v = {"id": f"{bodega}--{slug(nombre)}"[:120].rstrip("-"), "bodega": bodega, "nombre": nombre, "zona": "penedes", "figura": "DO", "tipo": tipo, "crianza": "sin-mencion",
                 "variedades": [{"variedad": u} for u in dict.fromkeys(uvas)], "premios": [], "puntuaciones": [], "verificado": True,
                 "fuentes": [{"url": url, "fecha": FECHA, "que": "ficha de vino en el buscador del Consejo Regulador: nombre, bodega, tipo y variedades"}]}
            vinos.setdefault(v["id"], v)
    Path("data/vinos/penedes.json").write_text(json.dumps(list(vinos.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"penedes.json: {len(vinos)} vinos de {len({v['bodega'] for v in vinos.values()})} bodegas")
    print("  bodegas del buscador sin ficha (vinos no cargados):", sin_bodega)
    print("  uvas sin identificar:", sorted(sin_uva))


if __name__ == "__main__":
    main()
