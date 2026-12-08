#!/usr/bin/env python3
"""Ingesta de zonas y variedades desde dos documentos del MAPA.

Uso:
  pdftotext -layout 04_igs_por_ccaa.pdf igs.txt
  pdftotext -layout top_vitis.pdf vitis.txt
  python3 scripts/ingesta/mapa.py igs.txt vitis.txt [--fecha AAAA-MM-DD]

Fuentes:
  Registro de DOP/IGP: https://www.mapa.gob.es/es/dam/jcr:fdf0c8b7-f92c-404b-ba48-0868c79cb514/04_igs_por_ccaa.pdf
  Variedades por IG:   https://www.mapa.gob.es/es/dam/jcr:0249fe88-d47a-45eb-b3ac-9e902068ce39/top_vitis.pdf

Reglas de fusión con data/ ya existente:
  - Una zona ya presente conserva sus campos y sus fuentes; se le añade expediente_ue.
  - Sus variedades con rol "principal" se respetan. Las del MAPA entran como "autorizada".
  - Las subzonas no se tocan (el registro no las lista).
"""
import json, re, sys, unicodedata, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
URL_IGS = "https://www.mapa.gob.es/es/dam/jcr:fdf0c8b7-f92c-404b-ba48-0868c79cb514/04_igs_por_ccaa.pdf"
URL_VITIS = "https://www.mapa.gob.es/es/dam/jcr:0249fe88-d47a-45eb-b3ac-9e902068ce39/top_vitis.pdf"

CCAA = {
    "ANDALUCÍA": "Andalucía", "ARAGÓN": "Aragón", "PRINCIPADO DE ASTURIAS": "Principado de Asturias",
    "BALEARES": "Illes Balears", "CANARIAS": "Canarias", "CANTABRIA": "Cantabria",
    "CASTILLA Y LEÓN": "Castilla y León", "CASTILLA-LA MANCHA": "Castilla-La Mancha", "CATALUÑA": "Cataluña",
    "EXTREMADURA": "Extremadura", "GALICIA": "Galicia", "LA RIOJA": "La Rioja", "MADRID": "Comunidad de Madrid",
    "COMUNIDAD DE MADRID": "Comunidad de Madrid", "MURCIA": "Región de Murcia", "REGIÓN DE MURCIA": "Región de Murcia",
    "NAVARRA": "Navarra", "COMUNIDAD FORAL DE NAVARRA": "Navarra", "PAÍS VASCO": "País Vasco",
    "COMUNIDAD VALENCIANA": "Comunitat Valenciana", "VALENCIA": "Comunitat Valenciana",
}
# Zonas que abarcan varias comunidades (el registro las agrupa como "supraautonómico").
SUPRA = {
    "cava": ["Cataluña", "Aragón", "Comunitat Valenciana", "Extremadura", "La Rioja", "Navarra", "País Vasco"],
    "jumilla": ["Región de Murcia", "Castilla-La Mancha"],
    "rioja": ["La Rioja", "País Vasco", "Navarra"],
    "ribera-del-queiles": ["Aragón", "Navarra"],
}
AMBITOS = {
    "AND": "Andalucía", "ARA": "Aragón", "AST": "Asturias", "BAL": "Illes Balears", "CAN": "Canarias",
    "CNT": "Cantabria", "CyL": "Castilla y León", "CLM": "Castilla-La Mancha", "CAT": "Cataluña",
    "EXT": "Extremadura", "GAL": "Galicia", "LRI": "La Rioja", "MAD": "Comunidad de Madrid",
    "MUR": "Región de Murcia", "NAV": "Navarra", "PVA": "País Vasco", "VAL": "Comunitat Valenciana",
}
# Nombres de IG en el documento de variedades que no coinciden con el slug del registro.
ALIAS_IG = {}
# Entradas del documento de variedades que no son IG de vino (errata del propio documento).
IGNORAR_IG = {"sierra-de-segura"}


def slug(texto):
    t = unicodedata.normalize("NFKD", texto.replace("·", "").replace("ñ", "n").replace("Ñ", "N"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", t)).strip("-")


def slug_zona(nombre):
    return slug(nombre.split(" / ")[0])


def leer_registro(ruta):
    zonas, ccaa, en_vinos, ultima = [], None, False, None
    fila = re.compile(r"^(DOP|IGP) (.+?)\s+(Vinos (?:D\.O\.\S*|de Pago|de Calidad|de la Tierra))\s{2,}\d\d/\d\d/\d{4}.*?\s(DOCa|DO|VP|VC|VT)\s+(P[DG][OI]-ES-\S+)\s*$")
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        cab = re.match(r"^\s+([A-ZÁÉÍÓÚÑ][A-ZÁÉÍÓÚÑ \-]+?)\s{2,}Total: \d+\s*$", linea)
        if cab:
            nueva = cab.group(1).strip()
            if nueva != ccaa:  # la cabecera se repite en cada salto de página: solo cambia de sección si cambia la comunidad
                ccaa, en_vinos = nueva, False
            ultima = None
            continue
        s = linea.strip()
        if s in ("Vinos", "Agroalimentarias", "Espirituosos"):
            en_vinos, ultima = s == "Vinos", None
            continue
        if not en_vinos:
            continue
        m = fila.match(linea)
        if m:
            ultima = {"sello": m.group(1), "nombre": m.group(2).strip(), "figura": m.group(4), "exp": m.group(5), "ccaa": ccaa}
            zonas.append(ultima)
        elif ultima and re.match(r"^\S", linea) and not re.search(r"\s{2,}", s) and not s.startswith(("Nombre oficial", "//", "DOP ", "IGP ", "IG ")):
            ultima["nombre"] = (ultima["nombre"] + " " + s).strip()  # nombre partido en dos líneas
        elif not s or "TOTAL DESGLOSADO" in s:
            pass
    return zonas


def leer_variedades(ruta):
    variedades, actual, modo = [], None, None
    for linea in Path(ruta).read_text(encoding="utf-8").splitlines():
        s = linea.strip()
        if s.startswith("Acrónimos de las CCAA"):
            break  # leyenda final
        m = re.match(r"^\d+ -> (.+) \((T|B)\.\)$", s)
        if m:
            actual = {"nombre": m.group(1).strip(), "color": "tinta" if m.group(2) == "T" else "blanca", "sin": "", "igs": []}
            variedades.append(actual)
            modo = None
            continue
        if actual is None or not s or s.startswith(("VARIEDADESxIG", "La variedad", "web de la UE")):
            continue
        if s.startswith("No se han registrado sinónimos"):
            modo = "igs"
            continue
        if s.startswith("Sinónimos ->"):
            actual["sin"], modo = s[len("Sinónimos ->"):].strip(), "sin"
            continue
        if re.match(r"^ {6,}\S", linea):  # filas de IG en tres columnas
            modo = "igs"
            actual["igs"] += [c.strip() for c in re.split(r"\s{2,}", s) if c.strip()]
        elif modo == "sin":
            actual["sin"] += " " + s
    for v in variedades:
        sinonimos = {}
        for trozo in re.findall(r"([^()]+?)\s*\(([^()]+)\)", v["sin"]):
            ambito = AMBITOS.get(trozo[1].strip(), trozo[1].strip())
            for nombre in trozo[0].strip(" ,.").split(","):
                nombre = nombre.strip()
                if nombre and nombre != v["nombre"]:
                    sinonimos.setdefault(nombre, [])
                    if ambito not in sinonimos[nombre]:
                        sinonimos[nombre].append(ambito)
        v["sinonimos"] = [{"nombre": n, "ambito": ", ".join(a)} for n, a in sinonimos.items()]
    return variedades


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
    registro, vitis = leer_registro(args[0]), leer_variedades(args[1])
    zonas = json.loads((RAIZ / "data/zonas.json").read_text(encoding="utf-8"))
    viejas_var = {v["id"]: v for v in json.loads((RAIZ / "data/variedades.json").read_text(encoding="utf-8"))}
    por_id = {z["id"]: z for z in zonas}
    f_igs = {"url": URL_IGS, "fecha": fecha, "que": "nombre, figura y expediente UE"}
    f_vit = {"url": URL_VITIS, "fecha": fecha, "que": "variedades autorizadas"}
    avisos = []

    # 1. Zonas del registro
    oficiales = set()
    for r in registro:
        zid = slug_zona(r["nombre"])
        oficiales.add(zid)
        ccaa = SUPRA.get(zid) or [CCAA.get(r["ccaa"], r["ccaa"].title())]
        if r["ccaa"] == "SUPRAAUTONÓMICO" and zid not in SUPRA:
            avisos.append(f"supraautonómica sin comunidades asignadas: {r['nombre']}")
        z = por_id.get(zid)
        if z is None:
            z = {"id": zid, "nombre": r["nombre"], "figura": r["figura"], "sello_ue": r["sello"], "zona_padre": None,
                 "ccaa": ccaa, "provincias": [], "tipos_vino": [], "variedades": [], "verificado": True, "fuentes": []}
            zonas.append(z)
            por_id[zid] = z
        else:
            if z["figura"] != r["figura"] or z["sello_ue"] != r["sello"]:
                avisos.append(f"{zid}: figura local {z['figura']}/{z['sello_ue']} ≠ registro {r['figura']}/{r['sello']}; se aplica el registro")
                z["figura"], z["sello_ue"] = r["figura"], r["sello"]
        z["expediente_ue"] = r["exp"]
        if not any(f["url"] == URL_IGS for f in z["fuentes"]):
            z["fuentes"].append(f_igs)
    for z in zonas:
        if not z.get("zona_padre") and z["id"] not in oficiales:
            avisos.append(f"zona local que no está en el registro: {z['id']}")

    # 2. Variedades y su relación con las zonas
    variedades, ids_var = [], set()
    for v in vitis:
        vid = slug(v["nombre"])
        if vid in ids_var:
            avisos.append(f"variedad duplicada tras normalizar: {v['nombre']}")
            continue
        ids_var.add(vid)
        reg = {"id": vid, "nombre": v["nombre"], "color": v["color"]}
        if v["sinonimos"]:
            reg["sinonimos"] = v["sinonimos"]
        variedades.append(reg)
        for ig in v["igs"]:
            zid = slug_zona(ig)
            zid = ALIAS_IG.get(zid, zid)
            if zid in IGNORAR_IG:
                continue
            z = por_id.get(zid)
            if z is None:
                avisos.append(f"IG del documento de variedades que no está en el registro: {ig}")
                continue
            if not any(u["variedad"] == vid for u in z["variedades"]):
                z["variedades"].append({"variedad": vid, "rol": "autorizada", "color": v["color"]})
            if not any(f["url"] == URL_VITIS for f in z["fuentes"]):
                z["fuentes"].append(f_vit)
    for vid, v in viejas_var.items():
        if vid not in ids_var:
            avisos.append(f"variedad local que no está en el documento del MAPA (se conserva): {v['nombre']}")
            variedades.append(v)
    for z in zonas:
        z["variedades"].sort(key=lambda u: (u["rol"] != "principal", u["variedad"]))

    zonas.sort(key=lambda z: z["id"])
    variedades.sort(key=lambda v: v["id"])
    (RAIZ / "data/zonas.json").write_text(json.dumps(zonas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (RAIZ / "data/variedades.json").write_text(json.dumps(variedades, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    dop = sum(1 for r in registro if r["sello"] == "DOP")
    print(f"Registro: {len(registro)} zonas ({dop} DOP, {len(registro) - dop} IGP)")
    print(f"Variedades: {len(vitis)} en el documento, {len(variedades)} en data/")
    print(f"Zonas en data/: {len(zonas)} · sin variedades: {sum(1 for z in zonas if not z['variedades'])}")
    for a in sorted(set(avisos)):
        print("AVISO", a)


if __name__ == "__main__":
    main()
