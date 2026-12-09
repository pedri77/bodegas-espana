"""Cruce de la DO Cava con el resto de fichas: una bodega, una ficha por comunidad autónoma.

Uso: python3 -I scripts/ingesta/cruce_cava.py
Las bodegas de la lista PARES tenían dos fichas en la misma comunidad: la de su denominación (Penedès, Utiel-Requena, Cariñena, Rioja)
y otra de la DO Cava. Se conserva la primera, que es la que usan los vinos, y se le suman la zona de Cava, las fuentes, las visitas
y la dirección si le faltaba. Los pares están revisados a mano: mismo nombre y mismo municipio (o un núcleo de ese municipio).
No se unen las que tienen sedes distintas (Perelada, Castelo de Pedregosa, López Morenas, Torrens Moliner) ni las de otra comunidad.
"""
import glob, json
from pathlib import Path

# nombre de la ficha de Cava -> id de la ficha que se conserva
PARES = {
    "Bodega San Valero": "carinena-bodegas-san-valero",
    "Bodegas Faustino": "oyon-oion-bodegas-faustino",
    "Bodegas Hispanosuizas": "requena-bodegas-hispano-suizas",
    "Bodegas Pinord": "vilafranca-del-penedes-pinord",
    "Bodegas Torre Oria": "requena-torre-oria",
    "Casa Ravella": "ordal-casa-ravella",
    "Castell D'Age": "la-beguda-baixa-castell-d-age",
    "Cava Miquel Pons": "la-granada-del-penedes-miquel-pons",
    "Cava Varias": "sant-sadurni-d-anoia-varias",
    "Cavas Hill": "moja-olerdola-cavas-hill",
    "Caves Naveran": "torrelavit-naveran",
    "Caves Planas Albareda": "vilobi-del-penedes-celler-planas-albareda",
    "Caves Romagosa Torné": "sant-marti-sarroca-romagosa-torne",
    "Caves Soler Jové": "sant-sadurni-d-anoia-soler-jove",
    "Caves Ventura Soler": "sant-sadurni-d-anoia-ventura-soler",
    "Caves Vilarnau": "sant-sadurni-d-anoia-vilarnau",
    "Celler Eudald Massana": "sant-pau-d-ordal-celler-eudald-massana",
    "Dominio de la Vega": "utiel-requena-dominio-de-la-vega",
    "Maset": "la-granada-cellers-maset",
    "Oriol Rossell": "sant-marcal-oriol-rossell",
    "Rovellats Cava": "sant-marti-sarroca-rovellats",
}

datos = {f: json.loads(Path(f).read_text(encoding="utf-8")) for f in sorted(glob.glob("data/bodegas/*.json"))}
por_id = {b["id"]: b for bs in datos.values() for b in bs}
vinos = {v["bodega"] for f in glob.glob("data/vinos/*.json") for v in json.loads(Path(f).read_text(encoding="utf-8"))}
cava = datos["data/bodegas/cava.json"]
unidas, quedan = 0, []
for b in cava:
    destino = por_id.get(PARES.get(b["nombre"], ""))
    if not destino or destino is b or b["id"] in vinos or not all(z.startswith("cava") for z in b["zonas"]):
        quedan.append(b)
        continue
    destino["zonas"] += [z for z in b["zonas"] if z not in destino["zonas"]]
    destino["fuentes"] += [f for f in b["fuentes"] if f not in destino["fuentes"]]
    for campo in ("direccion", "municipio", "web", "visitas", "experiencias", "coordenadas", "coordenadas_precision", "fundacion"):
        if b.get(campo) and not destino.get(campo) and not (campo.startswith("coordenadas") and destino.get("coordenadas")):
            destino[campo] = b[campo]
    unidas += 1
datos["data/bodegas/cava.json"] = quedan
for f, bs in datos.items():
    Path(f).write_text(json.dumps(bs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{unidas} fichas de Cava unidas a la de su otra denominación; quedan {len(quedan)} en cava.json")
