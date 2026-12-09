"""Bodega de cada vino de pago que aún no tenía ficha.

Uso: python3 -I scripts/ingesta/vinos_de_pago.py [--fecha AAAA-MM-DD]

Un vino de pago ampara una sola finca y, por ley (art. 24 de la Ley 24/2003), sus vinos se elaboran y embotellan en la bodega
situada en el propio pago. Por eso cada pago se corresponde con una bodega:
- Si ya había ficha de esa bodega (mismo nombre que el pago, o la fuente la nombra), se le añade la zona.
- Si no, se crea una ficha con el nombre del pago tal como figura en el registro. El municipio sale del pliego de condiciones
  (apartado de zona geográfica delimitada). No se inventan web ni dirección.
Es una tabla hecha a mano, leyendo cada pliego; la fuente de cada fila va en la propia ficha.
"""
import datetime, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c

MARCA = "vino de pago: bodega del propio pago (vinos_de_pago.py)"
CLM = "https://www.turismocastillalamancha.es/es/enogastronomia/vinos/d-o--vinos-de-pago-de-castilla-la-mancha"
# zona → (fichero, id de ficha existente o None, nombre si es nueva, municipio, provincia, ccaa, fuente extra (url, qué) o None)
PAGOS = {
    "bolandin": ("navarra.json", "navarra-bodega-pago-de-cirsus", None, "Ablitas", "Navarra", "Navarra",
                 ("https://boe.gob.es/boe/dias/2014/05/26/pdfs/BOE-A-2014-5518.pdf", "orden foral de reconocimiento del vino de pago, notificada a Bodegas Pago de Cirsus, S.L.")),
    "pago-de-otazu": ("navarra.json", "navarra-otazu", None, "Echauri", "Navarra", "Navarra", None),
    "prado-de-irache": ("navarra.json", "navarra-bodegas-irache", None, "Ayegui", "Navarra", "Navarra", None),
    "pago-de-arinzano": ("navarra.json", None, "Pago de Arínzano", "Aberin", "Navarra", "Navarra", None),
    "chozas-carrascal": ("cava.json", "requena-chozas-carrascal", None, "Requena", "Valencia", "Comunitat Valenciana", None),
    "tharsys": ("cava.json", "requena-pago-de-tharsys", None, "Requena", "Valencia", "Comunitat Valenciana", None),
    "los-balagueses": ("comunitat-valenciana.json", "requena-bodegas-vegalfaro", None, "Requena", "Valencia", "Comunitat Valenciana",
                       ("https://www.foodswinesfromspain.com/en/wine/regions/the-mediterranean-coast/los-balagueses-vp", "ficha del pago en Foods and Wines from Spain (ICEX): remite a la web de Vegalfaro")),
    "el-terrerazo": ("comunitat-valenciana.json", None, "Bodega Mustiguillo", "Utiel", "Valencia", "Comunitat Valenciana",
                     ("https://bodegamustiguillo.com/en/our-estates/finca-el-terrerazo/", "web de la bodega: El Terrerazo es su finca de vino de pago")),
    "vera-de-estenas": ("comunitat-valenciana.json", None, "Vera de Estenas", "Utiel", "Valencia", "Comunitat Valenciana", None),
    "la-jaraba": ("castilla-la-mancha.json", "el-provencio-pago-de-la-jaraba", None, "El Provencio", "Cuenca", "Castilla-La Mancha", (CLM, "listado de vinos de pago de Castilla-La Mancha")),
    "calzadilla": ("castilla-la-mancha.json", None, "Pago Calzadilla", "Huete", "Cuenca", "Castilla-La Mancha", (CLM, "listado de vinos de pago de Castilla-La Mancha")),
    "casa-del-blanco": ("castilla-la-mancha.json", None, "Pago Casa del Blanco", "Manzanares", "Ciudad Real", "Castilla-La Mancha", (CLM, "listado de vinos de pago de Castilla-La Mancha")),
    "el-vicario": ("castilla-la-mancha.json", None, "Pago El Vicario", "Ciudad Real", "Ciudad Real", "Castilla-La Mancha", (CLM, "listado de vinos de pago de Castilla-La Mancha")),
    "los-cerrillos": ("castilla-la-mancha.json", None, "Pago Los Cerrillos", "Argamasilla de Alba", "Ciudad Real", "Castilla-La Mancha", (CLM, "listado de vinos de pago de Castilla-La Mancha")),
    "pago-florentino": ("castilla-la-mancha.json", None, "Pago Florentino", "Malagón", "Ciudad Real", "Castilla-La Mancha", (CLM, "listado de vinos de pago de Castilla-La Mancha")),
    "vallegarcia": ("castilla-la-mancha.json", None, "Pago Vallegarcía", "Retuerta del Bullaque", "Ciudad Real", "Castilla-La Mancha", (CLM, "listado de vinos de pago de Castilla-La Mancha")),
    "rio-negro": ("castilla-la-mancha.json", None, "Pago Río Negro", "Cogolludo", "Guadalajara", "Castilla-La Mancha", None),
    "rosalejo": ("castilla-la-mancha.json", None, "Finca Valle del Rosalejo", "Anchuras", "Ciudad Real", "Castilla-La Mancha", None),
}


def main():
    fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
    zonas = {z["id"]: z for z in json.loads(Path("data/zonas.json").read_text(encoding="utf-8"))}
    ficheros, nuevas, sumadas = {}, 0, 0
    for zona, (fichero, existente, nombre, municipio, provincia, ccaa, extra) in PAGOS.items():
        z = zonas[zona]
        lista = ficheros.setdefault(fichero, json.loads((Path("data/bodegas") / fichero).read_text(encoding="utf-8")))
        fuentes = [{"url": z["pliego_url"], "fecha": fecha, "que": f"{MARCA}; pliego de condiciones: zona delimitada en {municipio}"}]
        if extra:
            fuentes.append({"url": extra[0], "fecha": fecha, "que": extra[1]})
        if existente:
            b = next(x for x in lista if x["id"] == existente)
            if zona not in b["zonas"]:
                b["zonas"].append(zona)
                sumadas += 1
            b.setdefault("municipio", municipio)
            b.setdefault("provincia", provincia)
            b["fuentes"] = [f for f in b["fuentes"] if MARCA not in f["que"] and (not extra or f["url"] != extra[0])] + fuentes
            continue
        lista[:] = [x for x in lista if not (x["zonas"] == [zona] and any(MARCA in f["que"] for f in x["fuentes"]))]
        org = z.get("consejo_regulador") or {}
        b = c._ficha_simple(zona, nombre, municipio, provincia, z["pliego_url"], ccaa=ccaa, que="")
        b["nombre"] = nombre
        b.pop("razon_social", None)
        if zona == "rosalejo" and org.get("web"):  # el MAPA da como órgano de gestión a la propia finca, con su web
            b["web"] = org["web"]
            fuentes.append({"url": "https://www.mapa.gob.es/es/alimentacion/temas/calidad-diferenciada/dop-igp/", "fecha": fecha, "que": "ficha del MAPA: órgano de gestión y web"})
        if extra and "bodegamustiguillo" in extra[0]:
            b["web"] = "https://bodegamustiguillo.com/"
        b["fuentes"] = fuentes
        lista.append(b)
        nuevas += 1
    for fichero, lista in ficheros.items():
        (Path("data/bodegas") / fichero).write_text(json.dumps(lista, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"vinos de pago: {nuevas} fichas nuevas, {sumadas} ya existentes a las que se añade la zona")


if __name__ == "__main__":
    main()
