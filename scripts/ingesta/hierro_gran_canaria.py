"""Bodegas de El Hierro y bodegas y vinos de Gran Canaria, desde la web de su Consejo Regulador.

Uso: python3 -I scripts/ingesta/hierro_gran_canaria.py <carpeta> [--fecha AAAA-MM-DD]
  <carpeta>/hierro.json ← [[nombre, municipio o null, [otras marcas], año de fundación?], …]. La web doelhierro.es carga sus «bodegueros»
                          con JavaScript, así que se leyó con navegador (estado de la página, 9 de diciembre de 2026) y se pasó a este
                          fichero solo con nombre, localidad, marcas y año; sin teléfono, correo ni persona responsable.
  <carpeta>/gc.html     ← https://vinosdegrancanaria.es/vinos-d-o-gran-canaria/ (vinos por pestañas: tintos, blancos, rosados y especiales)

Gran Canaria: la página da el vino y su bodega; no hay directorio aparte, así que las bodegas salen de ahí, solo con el nombre.
Las imágenes de esa página son de 2014: puede faltar alguna bodega reciente. No se copian las notas de cata.
"""
import datetime, html, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from mapa import slug
from listas import Fichas
from vinos_directorios import vino, crianza_de

URL_H, URL_G = "https://doelhierro.es/", "https://vinosdegrancanaria.es/vinos-d-o-gran-canaria/"
MARCA_H = "bodegueros del Consejo Regulador, leídos con navegador (hierro_gran_canaria.py)"
MARCA_G = "vinos y bodegas en la web del Consejo Regulador (hierro_gran_canaria.py)"


def ficha(zona, nombre, municipio, provincia, url, que):
    b = c._ficha_simple(zona, nombre, municipio, provincia, url, ccaa="Canarias", que=que)
    b["nombre"] = nombre
    b.pop("razon_social", None)
    return {k: v for k, v in b.items() if v is not None}


def hierro(F, carpeta):
    F.quitar("el-hierro", MARCA_H)
    n = {"nueva": 0, "suma": 0, "ya": 0}
    for nombre, municipio, marcas, *resto in json.loads((carpeta / "hierro.json").read_text(encoding="utf-8")):
        coop = nombre.startswith("S. Coop")
        b = ficha("el-hierro", marcas[0] if coop else nombre, municipio, "Santa Cruz de Tenerife", URL_H, f"{MARCA_H}; da nombre" + (", localidad" if municipio else "") + " y marcas")
        if coop:
            b["razon_social"] = nombre
        if marcas[1 if coop else 0:]:
            b["marcas"] = marcas[1 if coop else 0:]
        if resto and resto[0]:
            b["fundacion"] = resto[0]
        n[F.poner("canarias.json", b)] += 1
    print("el-hierro:", n)


def gran_canaria(F, carpeta):
    F.quitar("gran-canaria", MARCA_G)
    s = (carpeta / "gc.html").read_text(encoding="utf-8", errors="replace")
    limpio = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", t))).strip(" .")
    paneles = re.split(r'<div class="tabs__pane[^"]*" id="ui-tab-', s)[1:]
    assert len(paneles) == 4, "la página ya no tiene las cuatro pestañas"
    bodegas, vinos, n = {}, [], {"nueva": 0, "suma": 0, "ya": 0}
    for tipo_pestana, p in zip(("tinto", "blanco", "rosado", None), paneles):
        for v, bod in re.findall(r"<h2[^>]*>(.*?)</h2>\s*<h4[^>]*>(.*?)</h4>", p, flags=re.S):
            v, corto = limpio(v), c.capital(re.sub(r"^BODEGAS? ", "", limpio(bod)))
            corto = re.sub(r"\b(el|la|los|las)\b(?= [A-ZÁÉÍÓÚ])", lambda m: m.group(0).capitalize(), corto)
            corto = corto[0].upper() + corto[1:]
            clave = slug(corto)
            if clave not in bodegas:
                nombre = corto if re.match(r"(?i)viña|finca|señorío", corto) else f"Bodega {corto}"
                b = ficha("gran-canaria", nombre, None, "Las Palmas", URL_G, f"{MARCA_G}; da el nombre de la bodega junto a sus vinos")
                n[F.poner("canarias.json", b)] += 1
                bodegas[clave] = b["id"]
            tipo = tipo_pestana or ("generoso" if re.search(r"(?i)licor", v) else "dulce")
            generico = re.sub(r"\s*\(.*?\)", "", v)
            propio = not re.match(r"(?i)^(tinto|blanco|rosado|crianza|vino|dulce|malvas[ií]a|fermentado)( (joven|barrica|roble|tradicional|seco|semi-seco|dulce|de licor|\d+ meses|\d{4}|meses|barrica))*$", generico)
            nombre = v if propio else f"{corto} {generico.lower()}"
            nombre = c.capital(nombre) if nombre.isupper() else nombre
            vinos.append(vino(bodegas[clave], "gran-canaria", nombre, tipo, crianza_de(v), URL_G,
                              "vino y bodega en la web del Consejo Regulador" + ("" if propio else "; el nombre une la bodega con el tipo")))
    vinos = list({v["id"]: v for v in vinos}.values())
    Path("data/vinos/gran-canaria.json").write_text(json.dumps(vinos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("gran-canaria:", n, f"; {len(vinos)} vinos de {len({v['bodega'] for v in vinos})} bodegas")


if __name__ == "__main__":
    F, carpeta = Fichas(), Path(sys.argv[1])
    hierro(F, carpeta)
    gran_canaria(F, carpeta)
    F.guardar()
