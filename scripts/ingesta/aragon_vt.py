"""Bodegas de los vinos de la tierra de Aragón, desde el directorio oficial del Gobierno de Aragón.

Uso: python3 -I scripts/ingesta/aragon_vt.py [--fecha AAAA-MM-DD]
Fuente: «Indicaciones geográficas protegidas (IGP) vinícolas en Aragón. Directorio de bodegas con certificado. Campaña vitivinícola
2024/2025», PDF de una página enlazado desde la ficha de cada IGP en aragon.es. El robots.txt de aragon.es excluye /documents/, así que
el PDF no se descarga de forma automática: lo abrió el titular del proyecto y la lista se copió a mano el 10 de diciembre de 2026.
Las 18 son sociedades o cooperativas: se cargan razón social, domicilio de la bodega y web. Sin teléfono ni correo.
"""
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from listas import Fichas

URL = "https://www.aragon.es/documents/d/guest/directorio_bodegas_igp_2024_2025"
MARCA = "directorio de bodegas con certificado del Gobierno de Aragón, campaña 2024/2025 (aragon_vt.py)"
T, Z, H = "Teruel", "Zaragoza", "Huesca"
BODEGAS = [
    ("bajo-aragon", "Dominio del Maestrazgo, SA", "Pgno. El Royal, B12", "44550", "Alcorisa", T, "http://www.dominiomaestrazgo.es/"),
    ("bajo-aragon", "Amprius Lagar, SL", "Cooperativa, 9", "44626", "Arens de Lledó", T, "http://ampriuslagar.es/"),
    ("bajo-aragon", "Bodega Mas de Torubio, SCP", "Plaza del Carmen, 4", "44623", "Cretas", T, "https://masdetorubio.com/"),
    ("bajo-aragon", "Venta d'Aubert, SL", "Ctra. Valderrobres-Arnés, km 28", "44623", "Cretas", T, "https://www.ventadaubert.com/es/"),
    ("bajo-aragon", "Bodega Cooperativa Ntra. Sra. del Olivar, SCL", "Avda. Ntra. Sra. del Olivar, 31", "50131", "Lécera", Z, "http://bodegacooperativadelecera.es/"),
    ("bajo-aragon", "Bodega Borraz del Maestrazgo SL", "Extramuros, 1", "44560", "Las Planas", T, "http://bodegasborraz.com"),
    ("bajo-aragon", "Bodegas y Vinos de Lécera, SL", "Ctra. Zaragoza-Montalbán, s/n", "50131", "Lécera", Z, "http://www.bodegastempore.com/"),
    ("bajo-aragon", "Bodegas Crial Lledó, SL", "Arrabal de la Fuente, 23", "44624", "Lledó", T, "https://bodegascrial.es/"),
    ("bajo-aragon", "Sociedad Cooperativa Agrícola San Lorenzo", "Avda. Aragón, 110", "50710", "Maella", Z, "http://www.magalia.org/"),
    ("bajo-aragon", "Tierramaestrazgo, SL", "Ctra. de Aguaviva, 33", "44564", "Mas de las Matas", T, "http://tierramaestrazgo.com/"),
    ("bajo-aragon", "Cooperativa Sindical del Campo", "Pol. Industrial Torre Sancho 42, par. 24", "44580", "Valderrobres", T, None),
    ("ribera-del-gallego-cinco-villas", "Cooperativa Agrícola Virgen de la Corona", "Avda. Cooperativista Santiago Máximo Samper, s/n", "22270", "Almudévar", H, "http://www.covico.es/"),
    ("ribera-del-gallego-cinco-villas", "Edra Bodegas y Viñedos, SL", "Ctra. A-132, km 26", "22800", "Ayerbe", H, "http://www.bodega-edra.com/"),
    ("ribera-del-gallego-cinco-villas", "Bodegas Ejeanas, SL", "Avda. Cosculluela, 23, bajo", "50600", "Ejea de los Caballeros", Z, "http://www.bodegasejeanas.com/"),
    ("ribera-del-gallego-cinco-villas", "Bodegas Pegalaz, SL", "Ctra. A-1202, km 7", "22806", "Santa Eulalia de Gállego", Z, "http://bodegaspegalaz.com/"),
    ("ribera-del-jiloca", "Sdad. Coop. Agraria Santo Tomás de Aquino", "Av. Madrid, 39", "50360", "Daroca", Z, "http://www.marquesdedaroca.com/"),
    ("valdejalon", "Epilense de Vinos y Viñedos, SL", "San Agustín, 7", "50290", "Épila", Z, "https://www.vinoslopez.com/"),
    ("valle-del-cinca", "Valonga, SA", "Monte Valonga, s/n", "22533", "Belver de Cinca", H, "https://www.valonga.com/"),
]

F = Fichas()
for z in {b[0] for b in BODEGAS}:
    F.quitar(z, MARCA)
n = {"nueva": 0, "suma": 0, "ya": 0}
for zona, nombre, calle, cp, municipio, provincia, web in BODEGAS:
    b = c._ficha_simple(zona, nombre, municipio, provincia, URL, calle=calle, cp=cp, sitio=web, ccaa="Aragón", que=MARCA + "; da razón social, domicilio y web")
    # Todas son personas jurídicas (el directorio da la forma social): la dirección va siempre, también en SCP, SCL y cooperativas.
    b["direccion"] = f"{calle}, {cp} {municipio}"
    m = re.match(r"(.+?),? (SCP|SCL)$", nombre)
    if m:
        b["nombre"], b["razon_social"] = m.group(1), nombre
    b["nombre"] = b["nombre"].replace("Sdad. Coop.", "Sociedad Cooperativa")
    n[F.poner("aragon.json", {k: v for k, v in b.items() if v is not None})] += 1
F.guardar()
print(n)
