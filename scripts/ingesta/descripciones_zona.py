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
    "cataluna": "Clima mediterráneo con más de 2.500 horas de sol al año y una media de 14 a 15 °C. La lluvia va de 350 mm en las áreas más secas a más de 600 en las húmedas; la costa es suave y el interior, continental, con inviernos fríos y veranos muy calurosos.",
    "utiel-requena": "Meseta del tramo oriental de la Cordillera Ibérica, inclinada hacia el Mediterráneo, con 720 metros de altitud media y hasta unos 905 en lo más alto. La altitud da al clima rasgos continentales y fuertes oscilaciones térmicas.",
    "bierzo": "Comarca rodeada por un cordón de montañas, con influencia atlántica: lluvias abundantes y temperatura media suave, pero con fuerte oscilación térmica. La viña ocupa laderas de suelos franco-arcillosos con pizarra y cuarcita, y llega a superar los 1.000 metros.",
    "montsant": "Semicírculo de montañas: las sierras de Montsant y La Llena al norte, Argentera, Colldejou y Llaberia al este, y La Figuera al oeste. Al sur se abre hacia el Ebro, adonde bajan los ríos Siurana y Montsant. Relieve abrupto y suelos muy variados.",
    "montilla-moriles": "Sur de la provincia de Córdoba, en la campiña del valle del Guadalquivir, entre 125 y 600 metros y con la Subbética al sureste. Terreno ondulado de pendientes suaves; veranos largos, cálidos y secos, e inviernos cortos y relativamente suaves.",
    "ribeiro": "Relieve accidentado y suelos en su mayoría graníticos. El carácter ligeramente continental marca una diferencia notable entre el día y la noche. La vid ocupa las laderas mejor orientadas, muchas veces en bancales.",
    "monterrei": "Valle del Támega, afluente del Duero. Conviven tres tipos de suelo: pizarrosos y esquistosos, graníticos y arenosos, y sedimentarios.",
    "costers-del-segre": "Extremo occidental de Cataluña, en Lleida: 71 municipios de la cuenca del Segre, entre los Pirineos al norte y la sierra de Prades y el Ebro al sur. Ocupa parte de la depresión central catalana y del Prepirineo, con unas 4.000 hectáreas.",
    "manchuela": "Entre los valles del Júcar y del Cabriel, sobre suelos arcillosos de base caliza. Viñedos de 600 a 1.100 metros en clima continental, con influencia de los vientos húmedos de Levante.",
    "tacoronte-acentejo": "Franja de 23 km en la vertiente norte de Tenerife, sobre las laderas que bajan de la Cordillera Dorsal al Atlántico. Con 2.422 hectáreas, es la zona de viñedo más densa de Canarias.",
    "cigales": "Centro de la cuenca del Duero, con el Pisuerga como río principal. Suelos de arenas, calizas y gredas yesíferas sobre arcillas y margas.",
    "somontano": "El río Alcanadre parte la comarca en dos: el Somontano de Huesca al oeste y el de Barbastro al este, este con más cerros y barrancos. Se distinguen tres franjas: las sierras, el somontano propiamente dicho y las llanuras.",
    "arlanza": "Viñedos entre 750 y 1.200 metros, aislados de la influencia del mar por las montañas. Inviernos largos y rigurosos, veranos relativamente suaves y pocas lluvias, con sequía marcada en verano.",
    "cebreros": "Sistema Central, entre las cuencas del Alberche y del Tiétar, afluentes del Tajo. El macizo oriental de Gredos es el eje que separa ambas.",
    "gran-canaria": "La isla sube poco a poco desde la costa hasta los 1.950 metros del Pico de las Nieves. De la cumbre bajan barrancos hacia todas las vertientes, más pronunciados al oeste y al suroeste, y la variedad de microclimas es grande.",
    "arribes": "Extremo occidental de la cuenca del Duero. Llueve más que en el resto de la región, entre 575 y 800 mm al año, y el relieve crea grandes diferencias de temperatura dentro de la comarca.",
    "valdepenas": "A 705 metros de altitud media, sobre tierras calizas, arenosas y arcillosas de color rojo amarillento. Clima continental y seco: más de 2.500 horas de sol, máximas por encima de 40 °C, mínimas de -10 °C y entre 200 y 400 litros de lluvia al año.",
    "condado-de-huelva": "Depresión del Guadalquivir, en el sureste de la provincia de Huelva, desde las estribaciones de la sierra de Aracena hasta la costa, junto a Doñana. Terrenos llanos o ligeramente ondulados.",
    "mentrida": "Norte de Toledo, lindando con Ávila y Madrid, al pie de la parte oriental de Gredos. La cruza el curso bajo del Alberche, entre barrancos y pequeños valles de pendiente suave, sobre suelos muy arenosos.",
    "campo-de-borja": "Noroeste de la provincia de Zaragoza, a 60 km de la capital, en la transición entre el Sistema Ibérico y el valle del Ebro. Altiplanicies suaves de 350 a 700 metros, más accidentadas al oeste, junto al Moncayo.",
    "carinena": "Llanura cerrada al suroeste por las sierras ibéricas. En las estribaciones los suelos son pobres, con la roca muy cerca de la superficie; las colinas bajan después suavemente hasta el llano.",
    "la-palma": "Isla del noroeste de Canarias, de 708 km²: la parte emergida de un edificio volcánico de composición sobre todo basáltica.",
    "malaga": "Territorio montañoso, articulado por numerosas sierras. Las parcelas van del nivel del mar a los 1.000 metros, lo que da muchos microclimas. Clima mediterráneo de inviernos suaves, veranos secos y muchas horas de sol.",
    "el-hierro": "La isla más suroccidental de Canarias y la menor de las siete mayores, con 278 km². Sus cumbres no pasan de 1.520 metros y quedan dentro de la franja del mar de nubes, que es lo que más hace variar el clima de una zona a otra.",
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
