#!/usr/bin/env python3
"""Vinos del directorio del Consejo Regulador de la DOCa Rioja (variable dcWineryData de riojawine.com/es/vinos-rioja/).

Uso: python3 -I scripts/ingesta/vinos_rioja.py vinos.json bodegas.json [--fecha AAAA-MM-DD]
No se copian las notas de cata, los precios ni las imágenes. El directorio muestra como máximo 1.000 vinos.
"""
import json, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug, RAIZ

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
TIPO = {"Tinto": "tinto", "Blanco": "blanco", "Rosado": "rosado", "Espumoso": "espumoso"}
# «Genérico» es la categoría de Rioja para el vino sin mención de envejecimiento: no equivale a «joven»
CRIANZA = {"Genérico": "sin-mencion", "Crianza": "crianza", "Reserva": "reserva", "Gran Reserva": "gran-reserva"}
UVA = {"Tempranillo": "tempranillo", "Garnacha tinta": "garnacha-tinta", "Viura": "macabeo", "Graciano": "graciano", "Mazuelo": "mazuela",
       "Malvasía de Rioja": "alarije", "Tempranillo blanco": "tempranillo-blanco", "Garnacha blanca": "garnacha-blanca",
       "Maturana tinta": "maturana-tinta", "Maturana blanca": "maturana-blanca", "Sauvignon blanc": "sauvignon-blanc",
       "Chardonnay": "chardonnay", "Verdejo": "verdejo", "Turruntés de Rioja": "torrontes"}
SUB = {"Rioja Alta": "rioja--rioja-alta", "Rioja Alavesa": "rioja--rioja-alavesa", "Rioja Oriental": "rioja--rioja-oriental"}

vinos = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
directorio = {x["post_id"]: x["permalink"] for x in json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))}
bodegas = {f["url"]: b["id"] for b in json.loads((RAIZ / "data/bodegas/rioja.json").read_text(encoding="utf-8")) for f in b["fuentes"]}
salida, vistos, fuera = [], set(), 0
for x in vinos:
    bodega = bodegas.get(directorio.get(x["winery_post_id"]))
    tipos = x["attributes"].get("types") or []
    nombre = " ".join((x.get("name") or "").split())
    if not bodega or not nombre or not tipos or tipos[0] not in TIPO:
        fuera += 1; continue
    ident = f"{bodega}--{slug(nombre)}"
    if ident in vistos:
        fuera += 1; continue
    vistos.add(ident)
    mencion = (x["attributes"].get("aging") or [None])[0]
    origen = x["attributes"].get("origin") or []
    uvas = list(dict.fromkeys(UVA[g["name"]] for g in (x.get("grapes") or []) if g["name"] in UVA))
    que = "ficha de vino del Consejo Regulador: " + ", ".join([tipos[0].lower()] + ([mencion] if mencion else []) + origen)
    salida.append({"id": ident, "bodega": bodega, "nombre": nombre, "zona": SUB.get(x.get("zone_name"), "rioja"), "figura": "DOCa",
                   "tipo": TIPO[tipos[0]], "crianza": CRIANZA.get(mencion, "otra" if mencion else "sin-dato"),
                   "variedades": [{"variedad": u} for u in uvas], "premios": [], "puntuaciones": [], "verificado": True,
                   "fuentes": [{"url": x["permalink"], "fecha": FECHA, "que": que}]})
(RAIZ / "data/vinos/rioja.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"rioja.json: {len(salida)} vinos de {len({v['bodega'] for v in salida})} bodegas; no cargados: {fuera}; con uvas: {sum(1 for v in salida if v['variedades'])}")
