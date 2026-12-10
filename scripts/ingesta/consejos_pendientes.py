"""Bodegas de las DO Binissalem, Almansa, Ycoden-Daute-Isora y Mondéjar, desde el directorio de la web de cada Consejo Regulador.

Uso: python3 -I scripts/ingesta/consejos_pendientes.py [--fecha AAAA-MM-DD]
Binissalem: https://binissalemdo.com/es/bodegas-do-binissalem/ agrupa las bodegas por municipio y enlaza la ficha de cada una, que da su web.
Almansa: https://denominacion-origen-almansa.com/bodegas/ dice que son 11 bodegas y muestra el logotipo de 10, enlazado a su web; no da municipio.
Ycoden-Daute-Isora: https://ycoden.com/nuestras-bodegas/ da el nombre de las cinco bodegas adscritas, sin municipio.
Mondéjar: https://domondejar.es/productores da los dos productores, una cooperativa y una sociedad, con dirección y web.
Listas copiadas a mano de esas páginas el 9 de diciembre de 2026: nombre comercial, municipio (si lo da) y web. Sin teléfono, correo ni dirección.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from listas import Fichas

URL_B, URL_A = "https://binissalemdo.com/es/bodegas-do-binissalem/", "https://denominacion-origen-almansa.com/bodegas/"
MARCA_B = "directorio de bodegas del Consejo Regulador (consejos_pendientes.py)"
MARCA_A = "bodegas agrupadas en la DO, en la web del Consejo Regulador (consejos_pendientes.py)"
BINISSALEM = [
    ("Bodega Biniagual", "Binissalem", "https://finca-biniagual.com/"),
    ("Bodegues José L. Ferrer", "Binissalem", "http://www.vinosferrer.com"),
    ("Vins Nadal", "Binissalem", "http://www.vinsnadal.es"),
    ("Ca'n Verdura Viticultors", "Binissalem", "http://www.vinscanverdura.com"),
    ("Ca'n Fumat", "Binissalem", "https://canfumat.com/"),
    ("Celler Jaume de Puntiró", "Santa Maria del Camí", "http://www.vinsjaumedepuntiro.com"),
    ("Celler Sebastià Pastor", "Santa Maria del Camí", "http://www.sebastiapastor.com"),
    ("Celler Can Ramis", "Sencelles", "https://canramis.com"),
    ("Vinya Taujana", "Santa Eugènia", "http://www.vinyataujana.es"),
]
ALMANSA = [
    ("Bodegas Piqueras", "https://bodegaspiqueras.com"),
    ("Bodega Santa Cruz de Alpera", "https://bodegasantacruz.com"),
    ("Bodegas Cano", "https://www.bodegascano.com"),
    ("Bodegas El Tanino", "https://bodegaseltanino.com"),
    ("Bodegas Atalaya", "https://bodegasatalaya.es"),
    ("Finca Fella", "https://www.fantiniwines.com/en/wines/finca-fella/"),
    ("Bodegas Matamangos", "https://www.matamangos.com/es/"),
    ("Pepe Rodríguez de Vera", "https://rodriguezdevera.com"),
    ("El Carrascal", "https://www.vinoselcarrascal.com/"),
    ("Hacienda El Espino", "https://haciendaelespino.com"),
]


def ficha(zona, nombre, municipio, provincia, ccaa, url, que, web):
    b = c._ficha_simple(zona, nombre, municipio, provincia, url, ccaa=ccaa, que=que)
    b["nombre"] = nombre
    b.pop("razon_social", None)
    b["web"] = web
    return {k: v for k, v in b.items() if v is not None}


URL_Y, URL_M = "https://ycoden.com/nuestras-bodegas/", "https://domondejar.es/productores"
MARCA_Y = "bodegas adscritas, en la web del Consejo Regulador (consejos_pendientes.py)"
MARCA_M = "productores de la DO, en la web del Consejo Regulador (consejos_pendientes.py)"
YCODEN = ["Bodegas Viñátigo", "Canales del Palmar", "Borja Pérez", "Bodegas Aceviño", "Bodegas Estrada"]
MONDEJAR = [
    ("SOCIEDAD COOPERATIVA SANTA MARIA MAGDALENA", "Avda. Constitución, 39", "https://cooperativasantamariamagdalena.es/"),
    ("BODEGAS MARISCAL S.L.", "Avda. Constitución, 37", "https://mariscal.es/"),
]

F = Fichas()
F.quitar("ycoden-daute-isora", MARCA_Y)
F.quitar("mondejar", MARCA_M)
n = {"nueva": 0, "suma": 0, "ya": 0}
for nombre in YCODEN:
    b = ficha("ycoden-daute-isora", nombre, None, "Santa Cruz de Tenerife", "Canarias", URL_Y, MARCA_Y + "; da solo el nombre", None)
    b.pop("web", None)
    n[F.poner("canarias.json", b)] += 1
print("ycoden-daute-isora:", n)
n = {"nueva": 0, "suma": 0, "ya": 0}
for nombre, calle, web in MONDEJAR:
    b = c._ficha_simple("mondejar", nombre, "Mondéjar", "Guadalajara", URL_M, calle=calle, cp="19110", sitio=web, ccaa="Castilla-La Mancha", que=MARCA_M + "; da dirección y web")
    n[F.poner("castilla-la-mancha.json", {k: v for k, v in b.items() if v is not None})] += 1
print("mondejar:", n)

F.quitar("binissalem", MARCA_B)
F.quitar("almansa", MARCA_A)
n = {"nueva": 0, "suma": 0, "ya": 0}
for nombre, municipio, web in BINISSALEM:
    n[F.poner("illes-balears.json", ficha("binissalem", nombre, municipio, "Illes Balears", "Illes Balears", URL_B, MARCA_B + "; da municipio y web", web))] += 1
print("binissalem:", n)
n = {"nueva": 0, "suma": 0, "ya": 0}
for nombre, web in ALMANSA:
    n[F.poner("castilla-la-mancha.json", ficha("almansa", nombre, None, "Albacete", "Castilla-La Mancha", URL_A, MARCA_A + "; da nombre y web, no el municipio", web))] += 1
print("almansa:", n)
F.guardar()
