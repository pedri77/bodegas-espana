"""Cifras oficiales de los vinos de la tierra (IGP): bodegas, superficie y viticultores de la campaña 2024/2025.

Uso: python3 -I scripts/ingesta/cifras_igp.py <vinos_igp_estadisticas_2025.xlsx> [--fecha AAAA-MM-DD]
Fuente: libro de estadísticas de vinos con IGP del MAPA (Subdirección General de Control de la Calidad Alimentaria), hojas «BODEGAS» y
«SUPERFICIE_VITICULTORES». Las IGP marcadas con (1) no aportaron datos esa campaña y se dejan sin cifras.
Requiere: pip install openpyxl
"""
import datetime, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug

URL = "https://www.mapa.gob.es/es/alimentacion/temas/calidad-diferenciada/estadisticas"
QUE = "bodegas, superficie y viticultores, campaña 2024/2025 (estadísticas de vinos con IGP del MAPA)"
FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()


def filas(libro, hoja):
    for r in libro[hoja].iter_rows(values_only=True):
        i = next((n for n, c in enumerate(r) if isinstance(c, str) and c.startswith("IGP ")), None)
        if i is not None:
            nombre = r[i][4:].split(" / ")[0]
            yield slug(re.sub(r"\s*\(\d\)", "", nombre)), "(1)" in nombre, r[i + 1:]


def main():
    import openpyxl
    libro = openpyxl.load_workbook(sys.argv[1], data_only=True)
    ruta = Path("data/zonas.json")
    zonas = json.loads(ruta.read_text(encoding="utf-8"))
    por_id = {z["id"]: z for z in zonas if z["figura"] == "VT"}
    sup = {i: v for i, sin, v in filas(libro, "SUPERFICIE_VITICULTORES") if not sin}
    n, fuera = 0, []
    for i, sin, v in filas(libro, "BODEGAS"):
        if i not in por_id:
            fuera.append(i)
            continue
        if sin or not isinstance(v[2], (int, float)):
            continue
        z = por_id[i]
        cifras = {"campana": "2024/2025", "bodegas_no_embotelladoras": int(v[0]), "bodegas_embotelladoras": int(v[1]), "bodegas_inscritas": int(v[2])}
        if i in sup:
            ha = sup[i][2] or sup[i][0]
            if ha:
                cifras["hectareas"] = round(float(ha), 2)
            cifras["viticultores"] = int(sup[i][3])
        z["cifras"] = cifras
        if not any(f["url"] == URL and f["que"] == QUE for f in z["fuentes"]):
            z["fuentes"].append({"url": URL, "fecha": FECHA, "que": QUE})
        n += 1
    ruta.write_text(json.dumps(zonas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{n} vinos de la tierra con cifras; sin zona: {fuera}; total de bodegas declaradas: {sum(z['cifras']['bodegas_inscritas'] for z in por_id.values() if z.get('cifras'))}")


if __name__ == "__main__":
    main()
