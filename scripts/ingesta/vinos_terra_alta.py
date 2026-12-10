"""Vinos de la DO Terra Alta, desde el catálogo en PDF que publica el Consejo Regulador en su web (doterraalta.com).

Uso: python3 -I scripts/ingesta/vinos_terra_alta.py <catalogo.pdf> <url del pdf> [--fecha AAAA-MM-DD]
El catálogo es una tabla: bodega, marca, tipo (un icono de color), mención y variedades. Se lee con pdfplumber por posición:
las líneas horizontales largas separan bodegas y las cortas, vinos. No se cargan los precios.
Requiere: pip install pdfplumber
"""
import datetime, json, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
COLOR = {(0.8, 0.851, 0.522): "blanco", (0.737, 0.055, 0.125): "tinto", (0.937, 0.686, 0.902): "rosado", (0.976, 0.906, 0.0): "espumoso", (0.918, 0.212, 0.467): "generoso"}
UVAS = {"garnatxa blanca": "garnacha-blanca", "garnatxa negra": "garnacha-tinta", "garnatxa": "garnacha-tinta", "garnatxa peluda": "garnacha-peluda", "carinyena": "mazuela", "samso": "mazuela",
        "macabeu": "macabeo", "sauvingnon": "sauvignon-blanc", "sauvignon": "sauvignon-blanc", "sauvignon blanc": "sauvignon-blanc", "ull de llebre": "tempranillo", "moscatell": "moscatel-de-alejandria",
        "ganatxa tintorera": "garnacha-tintorera", "garnatxa negre": "garnacha-tinta", "garnaxta blanca": "garnacha-blanca", "garnaxta negra": "garnacha-tinta", "garnaxta peluda": "garnacha-peluda",
        "muscat": "moscatel-de-grano-menudo", "uii de llebre": "tempranillo", "garnatxablanca": "garnacha-blanca", "macabeu ": "macabeo",
        "cabernet": "cabernet-sauvignon", "cabernet sauvignon": "cabernet-sauvignon", "garnatxa tintorera": "garnacha-tintorera", "garnatxa roja": "garnacha-roja", "garnatxa gris": "garnacha-roja"}
QUITA = {"celler", "cellers", "sl", "sccl", "coop", "cooperativa", "agricola", "de", "del", "la", "el", "i", "vins", "viticultors", "sant", "sat", "s", "d", "l"}


def plano(s):
    return "".join(ch for ch in unicodedata.normalize("NFD", s.lower()) if ch.isalnum() or ch == " ")


def clave(s):
    return " ".join(w for w in plano(s.replace("'", " ").replace("’", " ")).split() if w not in QUITA)


def filas(pdf):
    import pdfplumber
    for pagina in pdfplumber.open(pdf).pages:
        palabras = pagina.extract_words(extra_attrs=["size"])
        cab = [w["top"] for w in palabras if w["text"] == "CELLER" and w["size"] > 10]
        if not cab:
            continue
        horiz = sorted({round(l["top"]) for l in pagina.lines if l["x1"] - l["x0"] > 300 and l["top"] > cab[0]})
        grupos = [cab[0] + 15] + sorted({round(l["top"]) for l in pagina.lines if l["x1"] - l["x0"] > 300 and l["x0"] < 60 and l["top"] > cab[0]}) + [pagina.height]
        bandas = [cab[0] + 15] + horiz + [pagina.height]
        iconos = [(c["top"] + c["height"] / 2, COLOR[tuple(round(x, 3) for x in c["non_stroking_color"])]) for c in pagina.curves
                  if 325 < c["x0"] < 365 and isinstance(c.get("non_stroking_color"), (tuple, list)) and tuple(round(x, 3) for x in c["non_stroking_color"]) in COLOR]
        for a, b in zip(bandas, bandas[1:]):
            tipo = next((t for y, t in iconos if a < y < b), None)
            dentro = sorted((w for w in palabras if a < w["top"] + 4 < b and w["size"] > 10), key=lambda w: (round(w["top"] / 6), w["x0"]))
            col = lambda x0, x1: " ".join(w["text"] for w in dentro if x0 <= (w["x0"] + w["x1"]) / 2 < x1)
            marca = col(140, 306)
            if not tipo or not marca:
                continue
            ga, gb = next((x, y) for x, y in zip(grupos, grupos[1:]) if x <= (a + b) / 2 < y)
            bodega = " ".join(w["text"] for w in sorted((w for w in palabras if ga < w["top"] < gb and w["size"] < 8 and w["x0"] < 140), key=lambda w: (round(w["top"] / 4), w["x0"])))
            yield bodega, marca, tipo, col(431, 514), col(514, 627)


def main():
    pdf, url = sys.argv[1], sys.argv[2]
    variedades = {v["id"] for v in json.loads(Path("data/variedades.json").read_text(encoding="utf-8"))}
    fichas = {}
    for b in json.loads(Path("data/bodegas/cataluna.json").read_text(encoding="utf-8")):
        if "terra-alta" in b["zonas"]:
            for n in [b["nombre"], b.get("razon_social") or ""] + (b.get("marcas") or []):
                if clave(n):
                    fichas.setdefault(clave(n), b["id"])
    vinos, sin_ficha, sin_uva = {}, {}, set()
    for bodega, marca, tipo, mencion, uvas in filas(pdf):
        k = clave(bodega)
        ficha = fichas.get(k) or next((i for n, i in fichas.items() if k and (set(k.split()) <= set(n.split()) or set(n.split()) <= set(k.split()))), None)
        if not ficha:
            sin_ficha[bodega] = sin_ficha.get(bodega, 0) + 1
            continue
        m = plano(mencion)
        crianza = "gran-reserva" if "gran reserva" in m else "reserva" if "reserva" in m else "crianza" if "crianca" in m else "roble" if "roure" in m else "sin-mencion" if "jove" in m or not m else "otra"
        if tipo == "generoso" and "dolc" in m:
            tipo = "dulce"
        lista = []
        for u in re.split(r"\s*,\s*|\s+i\s+|\s{2,}", re.sub(r"\b(\w) (?=\w\b)", r"\1", uvas)):  # el PDF trae alguna variedad con las letras separadas
            u = " ".join(plano(u).split())
            u = {"garnatxablanca": "garnatxa blanca", "garnatxa negra garnatxa blanca": "garnatxa negra"}.get(u, u)
            if u:
                i = UVAS.get(u, slug(u))
                lista.append(i) if i in variedades else sin_uva.add(u)
        nombre = re.sub(r"\s*-\s*(vi [^-]*)\s*-\s*", r" (\1)", marca).strip()
        v = {"id": f"{ficha}--{slug(nombre)}"[:120].rstrip("-"), "bodega": ficha, "nombre": nombre, "zona": "terra-alta", "figura": "DO", "tipo": tipo, "crianza": crianza,
             "variedades": [{"variedad": u} for u in dict.fromkeys(lista)], "premios": [], "puntuaciones": [], "verificado": True,
             "fuentes": [{"url": url, "fecha": FECHA, "que": "catálogo de vinos del Consejo Regulador (PDF): marca, tipo, mención y variedades"}]}
        vinos.setdefault(v["id"], v)
    Path("data/vinos/terra-alta.json").write_text(json.dumps(list(vinos.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"terra-alta.json: {len(vinos)} vinos de {len({v['bodega'] for v in vinos.values()})} bodegas")
    print("bodegas del catálogo sin ficha:", sin_ficha)
    print("uvas sin identificar:", sorted(sin_uva))


if __name__ == "__main__":
    main()
