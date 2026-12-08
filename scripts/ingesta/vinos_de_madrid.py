#!/usr/bin/env python3
"""Carga las bodegas de la DO Vinos de Madrid desde la memoria anual del Consejo Regulador.

Uso:
  pdftotext -layout memoria-2023-min-41-80.pdf memoria.txt
  python3 scripts/ingesta/vinos_de_madrid.py memoria.txt [--fecha AAAA-MM-DD]

Fuente: https://vinosdemadrid.es/wp-content/uploads/2024/11/memoria-2023-min-41-80.pdf
Se cargan nombre, dirección de la bodega, municipio, web y marcas. No se cargan teléfonos,
correos ni nombres de personas físicas.
"""
import json, re, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug, RAIZ

URL = "https://vinosdemadrid.es/wp-content/uploads/2024/11/memoria-2023-min-41-80.pdf"
SUBZONAS = {"ARGANDA": "arganda", "NAVALCARNERO": "navalcarnero", "SAN MARTÍN": "san-martin-de-valdeiglesias", "EL MOLAR": "el-molar"}
# Nombre visible y razón social, por número de orden en el listado. Las personas físicas no se cargan.
NOMBRES = {
    1: ("El Regajal", "Compañía Garip Regajal, S.L."), 2: ("Vinícola de Arganda", "Vinícola de Arganda Sdad. Coop. Madrileña"),
    3: ("Bodega Ecológica Andrés Morate", None), 4: ("San Isidro de Belmonte", "San Isidro de Belmonte Sdad. Coop."),
    5: ("Bodega Jesús Díaz e Hijos", "Hnos. Díaz Ocaña, C.B."), 6: ("Bodegas Figueroa", None), 7: ("Bodegas y Viñedos Peral", None),
    8: ("Bodegas y Viñedos Pedro García", None), 9: ("Bodega Cinco Leguas", None), 10: ("Bodega Cooperativa San Roque", None),
    11: ("Bodega del Nero", "Bodega del Nero S.L."), 12: ("Bodegas Señorío de Val Azul", "Señorío de Val Azul, S.L."),
    13: ("Bodegas Licinia", "Bodegas Licinia, S.L."), 14: ("Bodegas Muss", None), 15: ("Bodega Cuarto Lote", None),
    16: ("Bodegas Tagonius", "Tagonius, S.L."), 17: ("Viña Bayona", "S.A.T. Nº 008 Viña Bayona"),
    18: ("Bodegas Pablo Morate", "Bodegas Pablo Morate S.L."), 19: ("Cooperativa del Campo San Isidro", None),
    20: ("Vinos Laguna", "V. y A. Laguna, S.L."), 21: ("Recespaña", "Recespaña, S. Coop."), 22: ("Vinos Jeromín", "Vinos Jeromín, S.L."),
    23: ("A Pie de Tierra", "A Dos Manos Vignerons, C.B."), 24: ("Marqués de Griñón Family Estates", "Pagos de Familia Marqués de Griñón, S.A."),
    25: ("Bodega Andrés Díaz", None), 26: ("Bodegas Muñoz Martín", "Muñoz Martín C.B."), 27: ("Bodega Aumesquet Garrido", None),
    28: ("Bodega Cooperativa Cristo del Humilladero", None), 29: ("Bodega Miguel Santiago", None), 30: ("Comando G", None),
    31: ("4 Monos Viticultores", "4 Monos Viticultores S.L."), 32: ("Bodega Ecológica Luis Saavedra", None),
    33: ("San Esteban Protomártir", "S.A.T. Nº 1.431 San Esteban Protomártir"), 34: ("Bodega Familia Cardeña", "Bodega Familia Cardeña, S.L."),
    35: ("Bodega Marañones", "Bodega Marañones S.L."), 36: ("Ca' di Mat", None), 37: ("Bodega Bernabeleva", None),
    38: ("Bodegas y Viñedos Valleyglesias", None), 39: ("Bodegas Don Álvaro de Luna", "S.A.T. Nº 2.906 Bodegas Don Álvaro de Luna"),
    40: ("Las Moradas de San Martín", "Viñedos de San Martín, S.L."), 41: ("Bodega y Viñedos Tierra Calma", "Konexia S.L."),
    42: ("Bodegas Nueva Valverde", "Bodegas Nueva Valverde, S.A."), 43: ("Bodega Virgen de la Poveda", "S.A.T. Nº 1.679 Bodega Virgen de la Poveda"),
    44: ("Tinta Castiza", None), 45: ("Bodegas Viña Bardela", None),
}
# Direcciones que el listado da en un formato que no se puede leer de forma automática. None = el listado solo da una oficina en Madrid.
DIRECCIONES = {
    1: "Antigua Ctra. de Andalucía, N-IV, km 50,5", 28: "Avenida de la Constitución, s/n", 37: "Finca El Tablazo, Ctra. N-403, km 81,6",
    39: "Ctra. de Ávila, s/n", 40: "Pago de los Castillejos, Ctra. M-541, km 4,7", 42: None, 43: "C/ Méntrida, 20",
}
CP = {1: "28300", 37: "28680", 39: "28680", 40: "28680"}
WEBS = {31: None, 43: "https://www.bodegavirgendelapoveda.es/"}
MUNICIPIOS = {44: "El Molar", 45: "Venturada"}
MINUSCULAS = {"de", "del", "la", "las", "los", "el", "y"}
# El listado escribe algunos municipios sin tilde en la cabecera.
CORREGIR_MUNICIPIO = {"Nuevo Baztan": "Nuevo Baztán", "Villarejo de Salvanes": "Villarejo de Salvanés"}


def titulo(t):
    palabras = t.strip().lower().split()
    return " ".join(p if (p in MINUSCULAS and i) else p.capitalize() for i, p in enumerate(palabras))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
    lineas = [l.strip() for l in Path(args[0]).read_text(encoding="utf-8").splitlines()]
    a = next(i for i, l in enumerate(lineas) if l == "SUBZONA DE ARGANDA")
    b = next(i for i, l in enumerate(lineas) if i > a and l.startswith("5. Actividades"))
    entradas, subzona, municipio, actual = [], None, None, None
    for l in lineas[a:b]:
        if not l or re.match(r"^- \d+ -$", l):
            continue
        m = re.match(r"^SUBZONA (?:DE )?(.+)$", l)
        if m:
            subzona, municipio, actual = SUBZONAS[m.group(1).strip()], None, None
            continue
        m = re.match(r"^(\d+)\s*\.?\s*-\s*(.+)$", l)
        if m and int(m.group(1)) == len(entradas) + 1:
            actual = {"n": int(m.group(1)), "subzona": subzona, "municipio": municipio, "lineas": []}
            entradas.append(actual)
            continue
        if re.match(r"^[A-ZÁÉÍÓÚÑ ]+$", l) and l != "MUSEO DEL VINO" and not (actual and not actual["lineas"] and False):
            # cabecera de municipio (línea solo en mayúsculas, sin cifras ni puntuación)
            if actual is None or any("Marcas" in x for x in actual["lineas"]):
                municipio, actual = titulo(l), None
                continue
        if actual:
            actual["lineas"].append(l)

    bodegas = []
    for e in entradas:
        n, ls = e["n"], e["lineas"]
        nombre, razon = NOMBRES[n]
        municipio = MUNICIPIOS.get(n) or e["municipio"]
        municipio = CORREGIR_MUNICIPIO.get(municipio, municipio)
        i_cp = next((i for i, x in enumerate(ls) if re.search(r"\b28\d{3}\b", x) and slug(municipio) in slug(x)), None)
        cp = CP.get(n) or (re.search(r"\b(28\d{3})\b", ls[i_cp]).group(1) if i_cp is not None else None)
        calle = None
        if n in DIRECCIONES:
            calle = DIRECCIONES[n]
        elif i_cp is not None:
            antes = re.split(r",?\s*\b28\d{3}\b", ls[i_cp])[0].strip(" ,")
            calle = antes or (ls[i_cp - 1] if i_cp else None)  # la calle va en la misma línea que el código postal, o en la anterior
        web = WEBS[n] if n in WEBS else None
        if n not in WEBS:
            for x in ls:
                m = re.search(r"(?:https?://)?(www\.[\w.-]+\.[a-z]{2,})", x.replace("www. ", "www."))
                if m:
                    web = "https://" + m.group(1).lower() + "/"
                    break
        i_m = next((i for i, x in enumerate(ls) if x.startswith("Marcas")), None)
        marcas = []
        if i_m is not None:
            texto = " ".join(ls[i_m:]).split(":", 1)[1]
            marcas = [re.sub(r"\s+", " ", t).strip(" .") for t in re.split(r",(?![^(]*\))|\.\s+(?=[A-ZÁÉÍÓÚ])", texto) if t.strip(" .")]
        b = {"id": f"{slug(municipio)}-{slug(nombre)}", "nombre": nombre}
        if razon:
            b["razon_social"] = razon
        b["zonas"] = [f"vinos-de-madrid--{e['subzona']}"]
        if calle and cp:
            b["direccion"] = f"{calle}, {cp} {municipio}"
        b.update(municipio=municipio, provincia="Madrid", ccaa="Comunidad de Madrid")
        if web:
            b["web"] = web
        if marcas:
            b["marcas"] = marcas
        b.update(detalle="basico", verificado=True, fuentes=[{"url": URL, "fecha": fecha, "que": "listado oficial de bodegas, memoria 2023 del Consejo Regulador"}])
        bodegas.append(b)

    destino = RAIZ / "data/bodegas/comunidad-de-madrid.json"
    previas = {x["id"]: x for x in (json.loads(destino.read_text(encoding="utf-8")) if destino.exists() else [])}
    for b in bodegas:  # conserva lo curado a mano en cargas anteriores
        viejo = previas.get(b["id"])
        if viejo:
            for k in ("experiencias", "coordenadas", "fundacion", "visitas", "ids_externos"):
                if k in viejo:
                    b[k] = viejo[k]
            if viejo.get("detalle") != "basico":
                b["detalle"] = viejo["detalle"]
    destino.write_text(json.dumps(bodegas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(bodegas)} bodegas")
    for b in bodegas:
        print(f"  {b['zonas'][0].split('--')[1][:10]:10} | {b['municipio']:28} | {b['nombre']:42} | {b.get('direccion', '(sin dirección)')} | {b.get('web', '-')} | {len(b.get('marcas', []))} marcas")


if __name__ == "__main__":
    main()
