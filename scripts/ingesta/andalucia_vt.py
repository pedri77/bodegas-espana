"""Bodegas de vinos de la tierra de Andalucía que declaran la mención en primera persona.

Uso: python3 -I scripts/ingesta/andalucia_vt.py [--fecha AAAA-MM-DD]
Andalucía no publica un listado de bodegas por vino de la tierra. Solo se cargan las bodegas cuya propia web (o su ficha en una asociación
empresarial, redactada en primera persona) dice que elabora bajo esa indicación. Cada página se abrió y se comprobó el 10 de diciembre de 2026.
No se usan guías, tiendas ni cartas de vinos de terceros como prueba: las bodegas que solo aparecen ahí quedan pendientes.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from listas import Fichas

MARCA = "la bodega declara en su web que elabora bajo esta indicación (andalucia_vt.py)"
BODEGAS = [
    ("cadiz", "Miguel Domecq", None, "Cádiz", "https://migueldomecq.com/bodega/elaboracion/", "https://migueldomecq.com/"),
    ("cumbres-del-guadalfeo", "Finca Cuatro Vientos", None, "Granada", "https://www.bodegacuatrovientos.es/4v-cumbres-guadalfeo", "https://www.bodegacuatrovientos.es/"),
    ("torreperogil", "Cooperativa La Misericordia", "Torreperogil", "Jaén", "https://cooperativalamisericordia.es/vinos-igp-de-torreperogil/", "https://cooperativalamisericordia.es/"),
    ("villaviciosa-de-cordoba", "Bodegas del Névalo", None, "Córdoba", "https://olivareradelguadiato.com/vino/", "https://olivareradelguadiato.com/"),
    ("altiplano-de-sierra-nevada", "Bodega Méndez Moya", "Dólar", "Granada", "https://www.empresariosguadix.com/socios/bodega-mendez-moya/", None),
]

F = Fichas()
for z in {b[0] for b in BODEGAS}:
    F.quitar(z, MARCA)
n = {"nueva": 0, "suma": 0, "ya": 0}
for zona, nombre, municipio, provincia, url, web in BODEGAS:
    b = c._ficha_simple(zona, nombre, municipio, provincia, url, ccaa="Andalucía", que=MARCA)
    b["nombre"] = nombre
    b.pop("razon_social", None)
    if web:
        b["web"] = web
    n[F.poner("andalucia.json", {k: v for k, v in b.items() if v is not None})] += 1
F.guardar()
print(n)
