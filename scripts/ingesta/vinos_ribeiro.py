#!/usr/bin/env python3
"""Tipos de vino certificados por bodega en la DO Ribeiro («Adegas con produto certificado», PDF del Consello Regulador).

Uso: pdftotext -layout certificado.pdf certificado.txt; python3 -I scripts/ingesta/vinos_ribeiro.py certificado.txt URL_DEL_PDF [--fecha AAAA-MM-DD]
El listado da tipos de vino certificados, no marcas. Solo se enlazan las razones sociales que coinciden con una bodega ya cargada;
los titulares que son personas físicas no se cargan ni se emparejan con una marca.
"""
import json, re, sys, datetime, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug, RAIZ

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
TIPOS = {"Ribeiro Castes Branco": ("blanco", "sin-mencion"), "Ribeiro Branco": ("blanco", "sin-mencion"), "Ribeiro Castes Tinto": ("tinto", "sin-mencion"),
         "Ribeiro Tinto": ("tinto", "sin-mencion"), "Ribeiro Barrica Branco": ("blanco", "otra"), "Ribeiro Barrica Tinto": ("tinto", "otra"),
         "Ribeiro Tostado Branco": ("dulce", "otra"), "Ribeiro Tostado Tinto": ("dulce", "otra"), "Ribeiro Branco Escumoso": ("espumoso", "sin-mencion")}


def clave(t):
    t = unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode()
    t = re.sub(r"\b(s\.?l\.?u?|s\.?a\.?t?|s\.?c\.?|s\.? ?coop\.?( galega)?|c\.?b\.?|sociedade cooperativa galega)\b\.?", "", t)
    return re.sub(r"[^a-z0-9]", "", t)


titular, certificados = None, {}
for l in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    m = re.match(r"^\s{0,3}(\S.*?)\s{2,}(Ribeiro .+?)\s{2,}\d\d/\d\d/\d{4}\s+(\d\d/\d\d/\d{4})", l)
    n = re.match(r"^\s{20,}(Ribeiro .+?)\s{2,}\d\d/\d\d/\d{4}\s+(\d\d/\d\d/\d{4})", l)
    if m:
        titular = m.group(1).strip()
        certificados.setdefault(titular, []).append(m.group(2).strip())
    elif n and titular:
        certificados[titular].append(n.group(1).strip())
bodegas = {}
for b in json.loads((RAIZ / "data/bodegas/galicia.json").read_text(encoding="utf-8")):
    if "ribeiro" in b["zonas"]:
        bodegas[clave(b["nombre"])] = b["id"]
        if b.get("razon_social"):
            bodegas[clave(b["razon_social"])] = b["id"]
vinos, sin = [], 0
for titular, tipos in certificados.items():
    bodega = bodegas.get(clave(titular))
    if not bodega:
        sin += 1; continue
    for t in dict.fromkeys(tipos):
        if t not in TIPOS:
            continue
        tipo, crianza = TIPOS[t]
        vinos.append({"id": f"{bodega}--{slug(t)}", "bodega": bodega, "nombre": t, "zona": "ribeiro", "figura": "DO", "tipo": tipo, "crianza": crianza,
                      "variedades": [], "premios": [], "puntuaciones": [], "verificado": True,
                      "fuentes": [{"url": sys.argv[2], "fecha": FECHA, "que": "tipo de vino certificado por el Consello Regulador; es una categoría, no una marca"}]})
(RAIZ / "data/vinos/ribeiro.json").write_text(json.dumps(vinos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"ribeiro.json: {len(vinos)} tipos de vino certificados de {len({v['bodega'] for v in vinos})} bodegas; titulares sin emparejar: {sin} de {len(certificados)}")
