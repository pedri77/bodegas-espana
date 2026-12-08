#!/usr/bin/env python3
"""Contrasta listados de candidatos en CSV (transcritos a mano o por otra herramienta) con la fuente oficial descargada,
y solo entonces los incorpora. Se ejecuta después de los cargadores de consejos.py.

Uso: python3 -I scripts/ingesta/candidatos_csv.py <dir_csv> <dir_fuentes> [--fecha AAAA-MM-DD]
  dir_csv:     leon.csv, zamora.csv, cebreros.csv, cigales.csv (cabecera común de 11 columnas)
  dir_fuentes: leon.txt (PDF de operadores certificados pasado a texto), zam.html, cebreros.b.html, cigales.html
Regla: un nombre o un municipio del CSV solo se usa si aparece en la fuente oficial. Lo que no aparece se descarta.
"""
import csv, json, re, sys, html, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c

CSV, SRC = Path(sys.argv[1]), Path(sys.argv[2])
F = c.FECHA
DESTINO = c.RAIZ / "data/bodegas/castilla-y-leon.json"
k = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
nucleo = lambda t: k(re.sub(r"\b(bodegas?|coop\.?|cooperativa|sdad\.?|viñedos|vinos|s\.?l\.?|s\.?a\.?)\b|[&,.]| y ", " ", t, flags=re.I))
filas = lambda n: list(csv.DictReader((CSV / n).open(encoding="utf-8-sig")))
texto = lambda n: k(html.unescape(re.sub(r"<[^>]+>", " ", (SRC / n).read_text(encoding="utf-8", errors="ignore"))))
todas = json.loads(DESTINO.read_text(encoding="utf-8"))


def palabras_en(nombre, T):
    return all(k(w) in T for w in re.findall(r"\w+", re.sub(r",? ?S\.?[LA]\.?U?\.?$", "", nombre)) if len(w) > 3)


# León: directorio de operadores certificados (PDF)
T, URL = texto("leon.txt"), "https://doleon.es/wp-content/uploads/2025/07/Directorio-de-operadores-certificados-D.O.-Leon-03.07.26.pdf"
QUE = "figura en el directorio de operadores certificados del Consejo Regulador (03/07/2026)"
previas = {nucleo(b["nombre"]): b for b in todas if "leon" in b["zonas"]}
nuevas = cert = 0
for r in filas("leon.csv"):
    razon = r["razon_social"].strip()
    if not palabras_en(razon or r["nombre_comercial"], T):
        print("  León, no está en el PDF:", r["nombre_comercial"]); continue
    b = previas.get(nucleo(r["nombre_comercial"]))
    if b:
        if not any(q["url"] == URL for q in b["fuentes"]):
            b["fuentes"].append({"url": URL, "fecha": F, "que": QUE})
        cert += 1; continue
    municipio = r["municipio"].strip() if r["municipio"].strip() and k(r["municipio"]) in T else None
    n = c._ficha_simple("leon", r["nombre_comercial"].strip(), municipio, r["provincia"].strip() if municipio and r["provincia"].strip() else "León", URL, que=QUE)
    if razon and re.search(c.LEGAL, " " + razon, flags=re.I) and razon != n["nombre"]:
        n["razon_social"] = razon
    todas.append(n); nuevas += 1
print(f"León: {nuevas} bodegas nuevas del directorio de certificados; {cert} de las ya cargadas figuran en él")

# Tierra del Vino de Zamora: página de bodegas del Consejo
T, URL = texto("zam.html"), "https://www.tierradelvino.net/?page_id=51"
todas = [b for b in todas if "tierra-del-vino-de-zamora" not in b["zonas"]]
n_z = 0
for r in filas("zamora.csv"):
    if not palabras_en(r["nombre_comercial"], T):
        print("  Zamora, no está en la página:", r["nombre_comercial"]); continue
    municipio = r["municipio"].strip() if r["municipio"].strip() and k(r["municipio"]) in T else None
    todas.append(c._ficha_simple("tierra-del-vino-de-zamora", r["nombre_comercial"].strip(), municipio, r["provincia"].strip() or "Zamora", URL,
                                 sitio=c.web(r["web"]) if r["web"].strip() and k(r["web"].replace("www.", "")) in T else None, que="página de bodegas del Consejo Regulador"))
    n_z += 1
print(f"Tierra del Vino de Zamora: {n_z} bodegas")

# Cebreros y Cigales: municipios que faltaban, si la página de listado del Consejo los nombra
for zona, fichero, fuente in (("cebreros", "cebreros.csv", "cebreros.b.html"), ("cigales", "cigales.csv", "cigales.html")):
    T = texto(fuente)
    idx = {nucleo(b["nombre"]): b for b in todas if zona in b["zonas"]}
    puestos = 0
    for r in filas(fichero):
        b = idx.get(nucleo(r["nombre_comercial"]))
        m = r["municipio"].strip()
        if b and "municipio" not in b and m and k(m) in T:
            b["municipio"] = m; puestos += 1
    print(f"{zona}: {puestos} municipios añadidos; siguen sin municipio: {[b['nombre'] for b in idx.values() if 'municipio' not in b]}")

# Valles de Benavente, vinos de pago de Castilla y León y Valtiendas: mismo contraste, zona por fila
ZONAS = {"DOP Valles de Benavente": "valles-de-benavente", "DOP Abadía Retuerta": "abadia-retuerta", "DOP Dehesa Peñalba": "dehesa-penalba", "DOP Urueña": "uruena", "DOP Valtiendas": "valtiendas"}
for fichero, fuente, que in (("benavente.csv", "ben.html", "página de bodegas del Consejo Regulador"), ("pagos.csv", "pagos.html", "listado de DOP e IGP del ITACyL (Junta de Castilla y León)"), ("valtiendas.csv", "valt.html", "web del Consejo Regulador, leída con navegador")):
    if not (CSV / fichero).exists() or not (SRC / fuente).exists() or (SRC / fuente).stat().st_size < 500:
        print(f"{fichero}: sin fuente descargada; no se carga nada"); continue
    crudo = (SRC / fuente).read_text(encoding="utf-8", errors="ignore").lower()
    T = texto(fuente)
    n_ok = 0
    for r in filas(fichero):
        zona = ZONAS[r["zona"]]
        if not palabras_en(r["nombre_comercial"], T):
            print(f"  {fichero}, no está en la fuente:", r["nombre_comercial"]); continue
        todas = [b for b in todas if not (zona in b["zonas"] and nucleo(b["nombre"]) == nucleo(r["nombre_comercial"]))]
        municipio = r["municipio"].strip() if r["municipio"].strip() and k(r["municipio"]) in T else None
        dominio = re.sub(r"^https?://|^www\.", "", r["web"].strip().lower()).strip("/")
        nueva = c._ficha_simple(zona, r["nombre_comercial"].strip(), municipio, r["provincia"].strip(), r["url_fuente"].strip(), sitio=c.web(r["web"]) if dominio and dominio in crudo else None, que=que)
        razon = r["razon_social"].strip()
        if razon and razon != nueva["nombre"] and k(re.sub(r",? S\.[LA]\.$", "", razon)) in T:
            nueva["razon_social"] = razon
        marcas = [m.strip() for m in r["marcas"].split(";") if m.strip() and k(m) in T]
        if marcas:
            nueva["marcas"] = marcas
        todas.append(nueva); n_ok += 1
    print(f"{fichero}: {n_ok} bodegas")

ids = [b["id"] for b in todas]
assert len(ids) == len(set(ids)), [i for i in ids if ids.count(i) > 1]
DESTINO.write_text(json.dumps(todas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
