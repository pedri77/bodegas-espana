"""Descripción breve de cada zona (dónde está, relieve, clima), resumida a mano desde el apartado de factores naturales de su pliego.

Uso: python3 -I scripts/ingesta/descripciones_zona.py [--fecha AAAA-MM-DD]
Cada texto está escrito con palabras propias y solo recoge hechos que el pliego afirma (altitudes, lluvia, ríos, sierras); no se
copian frases del pliego ni se añaden valoraciones. La fuente es `pliego_url` de la zona. Se amplía zona a zona.
"""
import datetime, json, sys
from pathlib import Path

DESCRIPCIONES = {
    "ribera-del-duero": "Clima mediterráneo de marcado carácter continental, con influencia atlántica: templado, cálido y seco.",
    "la-mancha": "Llanura sin grandes alturas, de tierra rojiza y base caliza. Es una zona muy seca, con 300 a 350 mm de lluvia al año, más de 3.000 horas de sol y veranos que rozan los 45 °C.",
    "rias-baixas": "Viñedo atlántico de Pontevedra y A Coruña, cerca del mar y casi siempre por debajo de 300 metros, en los tramos bajos del Ulla, el Umia y el Miño. Temperaturas suaves y unos 1.300 mm de lluvia al año, con veranos más secos.",
    "priorat": "Comarca montañosa del centro de Tarragona, a 25 km del mar, en la cordillera Prelitoral y cerrada al norte por la sierra de Montsant. El río Siurana la cruza entre laderas muy empinadas, donde la viña apenas admite máquinas.",
    "rueda": "Tierras llanas y altas, entre 700 y 870 metros, con inviernos largos y fríos, heladas tardías en primavera y veranos calurosos y secos, que obligan a la cepa a buscar el agua en profundidad.",
    "toro": "Relieve suave modelado por el Duero y sus afluentes Talanda, Guareña y Hornija. Los viñedos están entre 620 y 840 metros, sobre suelos pardos calizos de areniscas y arcillas.",
    "jerez-xeres-sherry": "Noroeste de la provincia de Cádiz, entre el Guadalquivir al norte y el Atlántico al oeste y al sur. Ampara vinos y vinos de licor, que se distinguen por la práctica tradicional de la fortificación.",
    "ribeira-sacra": "Riberas del Miño y del Sil, entre el sur de Lugo y el norte de Ourense. Los ríos corren por cañones muy verticales y la vid se cultiva en bancales sobre pendientes fuertes: la llamada viticultura heroica.",
    "alicante": "Del Mediterráneo, al este, a la sierra de Oliva (1.153 m), al oeste, que la separa de la Meseta. Las brisas del mar entran hacia el interior por los pasillos que dejan las montañas y refrescan un viñedo con mucha insolación.",
    "vinos-de-madrid": "Entre el Sistema Central, al norte y al oeste, la Alcarria al este y el Tajo al sur. Seis ríos de la cuenca del Tajo cruzan la región de norte a sur y marcan las zonas de viñedo.",
    "valencia": "Interior de la provincia de Valencia, con clima suave por la cercanía del mar: unos 15 °C de media anual, veranos largos y secos, y unos 520 mm de lluvia al año, concentrados en primavera y otoño.",
    "terra-alta": "Territorio de interior próximo al Mediterráneo, entre sierras calizas prelitorales como los Ports, Pàndols y Cavalls. La viña se planta sobre todo entre 350 y 550 metros.",
    "valdeorras": "Comarca de Ourense que hace de puerta natural de Galicia, en el valle del Sil. Paisaje de granito y pizarra, con laderas muy pendientes en la margen izquierda del río y más suaves en la derecha.",
}

fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
ruta = Path("data/zonas.json")
zonas = json.loads(ruta.read_text(encoding="utf-8"))
n = 0
for z in zonas:
    if z["id"] in DESCRIPCIONES and z.get("pliego_url"):
        z["descripcion"] = DESCRIPCIONES[z["id"]]
        que = "pliego de condiciones: factores naturales, resumidos con palabras propias en la descripción"
        if not any(f["url"] == z["pliego_url"] and f["que"] == que for f in z["fuentes"]):
            z["fuentes"].append({"url": z["pliego_url"], "fecha": fecha, "que": que})
        n += 1
ruta.write_text(json.dumps(zonas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{n} zonas con descripción")
