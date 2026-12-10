"""Vino de la Tierra de Castilla y León: bodegas ya fichadas que declaran la mención en su propia web.

Uso: python3 -I scripts/ingesta/castilla_y_leon_vt.py [--fecha AAAA-MM-DD]
No hay listado público de bodegas de esta IGP (154 declaradas al MAPA en 2024/2025). Se partió de una lista de nombres aportada por el
titular del proyecto, sacada de una guía comercial y marcada por él como no publicable; esa lista NO se usa como fuente. De las bodegas de
la lista que ya tenían ficha y web, se abrió la web y se añadió la zona solo cuando la propia bodega nombra el Vino de la Tierra de
Castilla y León entre sus vinos. Comprobado el 10 de diciembre de 2026: 3 de 17 webs que respondieron. Bodegas Mauro queda fuera: su web solo recoge la mención en una
cita de un crítico y la ficha existente es la de su bodega del Bierzo.
"""
import datetime, glob, json, sys
from pathlib import Path

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
QUE = "la bodega nombra el Vino de la Tierra de Castilla y León entre sus vinos, en su propia web (castilla_y_leon_vt.py)"
DECLARAN = {
    "la-seca-bodegas-jose-pariente": "https://www.josepariente.com/",
    "villabanez-bodegas-vizar": "https://www.bodegasvizar.es/nuestros-vinos/",
    "curiel-de-duero-yllera-bodegas-vinedos": "https://www.grupoyllera.com/",
}

n = 0
for f in sorted(glob.glob("data/bodegas/*.json")):
    bs = json.loads(Path(f).read_text(encoding="utf-8"))
    toca = False
    for b in bs:
        if b["id"] in DECLARAN:
            if "castilla-y-leon" not in b["zonas"]:
                b["zonas"].append("castilla-y-leon")
            if not any(x["que"] == QUE for x in b["fuentes"]):
                b["fuentes"].append({"url": DECLARAN[b["id"]], "fecha": FECHA, "que": QUE})
            toca, n = True, n + 1
    if toca:
        Path(f).write_text(json.dumps(bs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{n} bodegas con la zona castilla-y-leon")
