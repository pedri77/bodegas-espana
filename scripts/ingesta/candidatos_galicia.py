#!/usr/bin/env python3
"""Añade a Galicia las bodegas de un CSV de candidatos que faltan en la web y que figuran en la fuente oficial descargada.
Se ejecuta después de los cargadores de consejos.py (que sustituyen la zona entera).

Uso: python3 -I scripts/ingesta/candidatos_galicia.py <dir_csv> <dir_fuentes>
  dir_csv:     rias-baixas.csv, ribeiro.csv, valdeorras.csv, monterrei.csv, barbanza.csv, betanzos.csv, morrazo.csv, valdomino.csv (cabecera común de 11 columnas)
  dir_fuentes: rb.txt (PDF de certificados de Rías Baixas pasado a texto), rib.html, val1.txt y val2.txt, mon.html, bar.txt, bet.txt, mor.txt (+ areeiros.html), vmo.txt
Regla: solo entra el nombre (o la razón social) que aparece en la fuente; el municipio, solo si también aparece. Sin dirección.
"""
import csv, glob, html, json, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c

CSV, SRC = Path(sys.argv[1]), Path(sys.argv[2])
DESTINO = c.RAIZ / "data/bodegas/galicia.json"
k = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
SIN_FORMA = lambda t: re.sub(r",?\s*\b(s\.?\s?l\.?(n\.e\.)?u?|s\.?\s?a\.?[tu]?|s\.?\s?c\.?(g\.)?|s\.?\s?coop\.?)\.?\s*$", "", t.strip(), flags=re.I)
nucleo = lambda t: k(re.sub(r"\b(bodegas?|adegas?|vi[ñn]edos|y|e|de|do|da|del|la|el)\b", " ", SIN_FORMA(t), flags=re.I))
texto = lambda ns: k(html.unescape(re.sub(r"<[^>]+>", " ", " ".join((SRC / n).read_text(encoding="utf-8", errors="ignore") for n in ns))))
ZONAS = [("rias-baixas.csv", ["rb.txt"], "rias-baixas", "figura en el listado de bodegas certificadas del Consejo Regulador (02/07/2026)"),
         ("ribeiro.csv", ["rib.html"], "ribeiro", "directorio de bodegas y colleiteiros del Consejo Regulador"),
         ("valdeorras.csv", ["val1.txt", "val2.txt"], "valdeorras", "listado de bodegas y listado de certificados del Consejo Regulador"),
         ("monterrei.csv", ["mon.html"], "monterrei", "directorio de bodegas del Consejo Regulador"),
         ("barbanza.csv", ["bar.txt"], "barbanza-e-iria", "operadoras certificadas de la IXP (Agacal, Xunta de Galicia)"),
         ("betanzos.csv", ["bet.txt"], "betanzos", "operadoras certificadas de la IXP (Agacal, Xunta de Galicia)"),
         ("morrazo.csv", ["mor.txt", "areeiros.html"], "ribeiras-do-morrazo", "operadoras certificadas de la IXP (Agacal, Xunta de Galicia)"),
         ("valdomino.csv", ["vmo.txt"], "valle-del-mino-ourense", "operadoras certificadas de la IXP (Agacal, Xunta de Galicia)")]

todas = json.loads(DESTINO.read_text(encoding="utf-8"))
otros = {b["id"] for f in glob.glob(str(c.RAIZ / "data/bodegas/*.json")) if Path(f) != DESTINO for b in json.loads(Path(f).read_text(encoding="utf-8"))}
for fichero, fuentes, zona, que in ZONAS:
    if not (CSV / fichero).exists() or not all((SRC / n).exists() for n in fuentes):
        print(f"{fichero}: falta el CSV o la fuente; no se carga nada"); continue
    T = texto(fuentes)
    ya = {nucleo(x) for b in todas if any(z == zona or z.startswith(zona + "--") for z in b["zonas"]) for x in (b["nombre"], b.get("razon_social", "")) if x}
    n_ok, fuera = 0, []
    for r in csv.DictReader((CSV / fichero).open(encoding="utf-8-sig")):
        nombre, razon = r["nombre_comercial"].strip(), r["razon_social"].strip()
        if nucleo(nombre) in ya or (razon and nucleo(razon) in ya):
            continue
        if not (k(SIN_FORMA(nombre)) in T or (razon and k(SIN_FORMA(razon)) in T)) or c._nombre_completo(nombre):
            fuera.append(nombre); continue
        municipio = r["municipio"].strip() if r["municipio"].strip() and k(r["municipio"]) in T else None
        b = c._ficha_simple(zona, SIN_FORMA(nombre) if razon else nombre, municipio, r["provincia"].strip() or "Ourense", r["url_fuente"].split(";")[0].strip(), ccaa="Galicia", que=que)
        if razon and k(SIN_FORMA(razon)) in T and razon != b["nombre"] and "razon_social" not in b:
            b["razon_social"] = c.capital(razon) if razon.isupper() else razon
        if b["id"] in otros or any(x["id"] == b["id"] for x in todas):
            fuera.append(nombre + " (id repetido)"); continue
        todas.append(b); ya.add(nucleo(nombre)); n_ok += 1
    print(f"{fichero}: {n_ok} añadidas; descartadas: {fuera}")
DESTINO.write_text(json.dumps(todas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
