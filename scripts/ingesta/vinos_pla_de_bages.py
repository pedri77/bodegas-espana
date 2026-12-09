"""Vinos de la DO Pla de Bages, desde el buscador de vinos de su Consejo Regulador (dopladebages.com/vins/).

Uso: python3 -I scripts/ingesta/vinos_pla_de_bages.py <vins.html> [--fecha AAAA-MM-DD]
La página lleva incrustada la lista de vinos («Nombre del vino - Bodega»), pero no su tipo: solo se cargan los vinos cuyo nombre
lo dice (negre, blanc, rosat, escumós, dolç). El resto se cuenta y se deja fuera en vez de adivinarlo. No se copian las notas de cata.
"""
import datetime, json, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug
import consejos as c

FECHA = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
URL = "https://dopladebages.com/vins/"
TIPO = [(r"escum[oó]s|brut", "espumoso"), (r"dol[çc]|ranci", "dulce"), (r"rosat", "rosado"), (r"negre|mand[oó]|sumoll", "tinto"), (r"blanc|picapoll|macabeu", "blanco")]
clave = lambda t: re.sub(r"[^a-z0-9]", "", "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn"))

s = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
guion = next(m for m in re.findall(r"<script[^>]*>(.*?)</script>", s, flags=re.S) if "REACTIVE_GRID" in m)
i = guion.find('{"ID":')
posts, _ = json.JSONDecoder().raw_decode(guion[guion.rfind("[", 0, i):])
bodegas = {clave(b["nombre"]): b["id"] for b in json.loads(Path("data/bodegas/cataluna.json").read_text(encoding="utf-8")) if "pla-de-bages" in b["zonas"]}
vinos, sin_tipo, sin_bodega = {}, [], set()
for p in posts:
    partes = re.split(r"\s+[-–]\s+", p["post_title"].strip())
    nombre, celler = (" - ".join(partes[:-1]), partes[-1]) if len(partes) > 1 else (partes[0], "")
    if re.match(r"(?i)^(molt )?més que paraules", celler):  # «Vino - Més Que Paraules Blanc»: la bodega va delante del tipo
        nombre, celler = celler, "Més Que Paraules"
    k = clave(celler)
    bodega = next((v for c, v in bodegas.items() if k and (k in c or c in k)), None)
    if not bodega:
        sin_bodega.add(celler)
        continue
    tipo = next((t for patron, t in TIPO if re.search(patron, nombre, flags=re.I)), None)
    if not tipo:
        sin_tipo.append(p["post_title"])
        continue
    nombre = c.capital(nombre) if nombre.isupper() else nombre[0].upper() + nombre[1:]
    marca = next(b["nombre"] for b in json.loads(Path("data/bodegas/cataluna.json").read_text(encoding="utf-8")) if b["id"] == bodega)
    completo = nombre if len(nombre.split()) > 1 and not re.match(r"(?i)^(negre|blanc|rosat)\b", nombre) else f"{marca} {nombre.lower()}"
    v = {"id": f"{bodega}--{slug(completo)}", "bodega": bodega, "nombre": completo, "zona": "pla-de-bages", "figura": "DO", "tipo": tipo, "crianza": "sin-mencion",
         "variedades": [], "premios": [], "puntuaciones": [], "verificado": True,
         "fuentes": [{"url": URL, "fecha": FECHA, "que": "buscador de vinos del Consejo Regulador: nombre y bodega; el tipo se deduce del nombre del vino"}]}
    vinos.setdefault(v["id"], v)
Path("data/vinos/pla-de-bages.json").write_text(json.dumps(list(vinos.values()), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"pla-de-bages.json: {len(vinos)} vinos de {len({v['bodega'] for v in vinos.values()})} bodegas; sin tipo en el nombre {len(sin_tipo)}; bodegas sin ficha {sorted(sin_bodega)}")
