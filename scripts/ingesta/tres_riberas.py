"""Bodegas de la IGP 3 Riberas (Navarra), desde la web de su asociación de bodegas elaboradoras y embotelladoras.

Uso: python3 -I scripts/ingesta/tres_riberas.py [--fecha AAAA-MM-DD]
Fuente: http://www.3riberas.com/es/nuestras-bodegas.html, que lista siete bodegas (las mismas siete que declara el MAPA en 2024/2025)
con domicilio y web. Copiado a mano el 10 de diciembre de 2026. Son sociedades y una cooperativa. Sin teléfono ni correo.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c
from listas import Fichas

URL = "http://www.3riberas.com/es/nuestras-bodegas.html"
MARCA = "bodegas de la asociación de la IGP 3 Riberas, en su web (tres_riberas.py)"
BODEGAS = [
    ("Bodega Inurrieta", "Ctra. Falces-Miranda de Arga, km 30", "31370", "Falces", "https://www.bodegainurrieta.com/"),
    ("Bodegas Piedemonte", "C/ Rúa Romana, s/n", "31390", "Olite", "https://www.piedemonte.com/"),
    ("Bodegas Manzanos", "Av. Zaragoza, 1", "31398", "Campanas", "https://bodegasmanzanos.com/"),
    ("Bodega Cirbonera, S. Coop.", "C/ Ribera, s/n", "31592", "Cintruénigo", "https://dominiolasierpe.com/"),
    ("Bodega Itxas Harri", None, "31522", "Monteagudo", None),
    ("Bodegas Gran Feudo", "Calle Ribera, 34", "31592", "Cintruénigo", "http://www.granfeudo.es"),
    ("Bodegas Príncipe de Viana", "Calle Mayor, 191", "31521", "Murchante", "http://www.principedeviana.com"),
]

F = Fichas()
F.quitar("3-riberas", MARCA)
n = {"nueva": 0, "suma": 0, "ya": 0}
for nombre, calle, cp, municipio, web in BODEGAS:
    b = c._ficha_simple("3-riberas", nombre, municipio, "Navarra", URL, calle=calle, cp=cp if calle else None, sitio=web, ccaa="Navarra", que=MARCA + "; da domicilio y web")
    r = F.poner("navarra.json", {k: v for k, v in b.items() if v is not None})
    n[r] += 1
    print(" ", r, b["id"], "|", b["nombre"])
F.guardar()
print(n)

# Las tres que ya tenían ficha por la DO Navarra no llevaban municipio: se completa con el de este directorio.
import json
ruta = Path("data/bodegas/navarra.json")
fichas = json.loads(ruta.read_text(encoding="utf-8"))
municipio = {c.nombre_y_razon(x[0])[0] if hasattr(c, "nombre_y_razon") else x[0]: x[3] for x in BODEGAS}
for f in fichas:
    if "3-riberas" in f["zonas"] and not f.get("municipio"):
        m = next((v for k, v in municipio.items() if k.lower() == f["nombre"].lower()), None)
        if m:
            f["municipio"], f["provincia"] = m, "Navarra"
ruta.write_text(json.dumps(fichas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
