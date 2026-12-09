"""Uvas principales, pliego de condiciones, órgano de gestión y tipos de vino de cada zona, desde el MAPA.

Uso: python3 -I scripts/ingesta/mapa_pliegos.py <carpeta> [--fecha AAAA-MM-DD]
  <carpeta>/vitis.pdf y vitis.txt   ← «Variedades de uva autorizadas en las Indicaciones Geográficas de España» (URL_VITIS; pdftotext -layout)
  <carpeta>/web/<expediente>.html   ← ficha «DOP/IGP - detalle» de cada zona en mapa.gob.es (enlazada desde ese PDF)
  <carpeta>/pdf/<expediente>.txt    ← pliego de condiciones en vigor de cada zona (pdftotext -layout del PDF enlazado)

Qué escribe en data/zonas.json:
- rol «principal» de cada uva, solo en las zonas donde el MAPA distingue principales (P) de secundarias (S);
  donde marca todas como principales no hay jerarquía que publicar y se anota `distingue_principales: false`.
- `registro_ue` (fecha de registro en la UE) y `pliego_url`.
- `consejo_regulador` (órgano de gestión: nombre, web, dirección postal) si la zona no lo tenía. Es una entidad, no una persona;
  no se guardan teléfonos ni correos.
- `tipos_vino`: detectados automáticamente en el texto del pliego, con patrones estrictos («vino blanco», «vino de licor»,
  «uvas sobremaduradas»…). Es una lectura automática: puede faltar algún tipo, y así lo dice la fuente de la ficha.
  Si la zona ya tenía tipos de otra fuente, se suman.
"""
import datetime, html, json, re, sys, unicodedata
from pathlib import Path
import pdfplumber

URL_VITIS = "https://www.mapa.gob.es/es/dam/jcr%3A87989633-9fd8-4418-af74-fe6a232e1e67/vitisxccaa.pdf"
MAPA = "https://www.mapa.gob.es"
ORDEN_TIPOS = ["tinto", "blanco", "rosado", "espumoso", "generoso", "dulce"]


def slug(texto):
    t = unicodedata.normalize("NFKD", texto.replace("·", "").replace("ñ", "n").replace("Ñ", "N"))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", t)).strip("-")


def leer_vitis(carpeta):
    """→ {expediente: {registro, vars: [(slug, P|S)], pliego, web_mapa}}"""
    igs, act = [], None
    for l in (carpeta / "vitis.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\s+(.+?)\s{2,}(DOP|IGP)\s{2,}(.+?)\s{2,}Fecha registro en UE :\s+(\d\d)/(\d\d)/(\d{4})", l)
        if m:
            act = {"nombre": m.group(1), "registro": f"{m.group(6)}-{m.group(5)}-{m.group(4)}", "vars": []}
            igs.append(act)
            continue
        m = re.search(r"Nº Expediente en UE :\s+(\S+)", l)
        if m and act:
            act["exp"] = m.group(1)
        elif "Núm. variedades de uva" in l:
            act = None
        elif act:
            act["vars"] += [(slug(a.strip()), c) for a, _, c in re.findall(r"(\S.*?) \((T|B)\.\)\((P|S)\)", l)]
    enlaces = []
    with pdfplumber.open(carpeta / "vitis.pdf") as pdf:
        for p in pdf.pages:
            enlaces += [h["uri"] for h in sorted(p.hyperlinks, key=lambda h: (round(h["top"]), h["x0"]))]
    grupos, g = [], None
    for u in enlaces:  # cada zona empieza con su enlace a GIview y sigue con el pliego y la ficha del MAPA
        if "tmdn.org" in u:
            g = []
            grupos.append(g)
        elif g is not None and "boe.es" not in u:
            g.append(u)
    assert len(grupos) == len(igs), "los enlaces del PDF no casan con las zonas"
    for i, g in zip(igs, grupos):
        i["pliego"] = next((u for u in g if u.lower().endswith(".pdf")), None)
        i["web_mapa"] = next((u for u in g if not u.lower().endswith(".pdf") and "mapa.gob.es" in u), None)
    return {i["exp"]: i for i in igs}


def leer_detalle(ruta):
    """Ficha «DOP/IGP - detalle»: enlace al pliego en vigor y órgano de gestión."""
    s = ruta.read_text(encoding="utf-8", errors="replace")
    t = re.sub(r"<(script|style|nav|header|footer)[^>]*>.*?</\1>", "", s, flags=re.S)
    t = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>', r"\n[[\1]] ", t)
    t = re.sub(r"\s*\n\s*", "\n", html.unescape(re.sub(r"<[^>]+>", "\n", t))).strip()
    d = {}
    m = re.search(r"\nPliego de condiciones\n(.*?)\n(?:Órgano de gestión|Enlaces a la normativa)", t, flags=re.S)
    if m:
        pdf = re.search(r"\[\[([^\]]+\.pdf)\]\]", m.group(1), flags=re.I)
        if pdf:
            d["pliego"] = MAPA + pdf.group(1) if pdf.group(1).startswith("/") else pdf.group(1)
    m = re.search(r"\nÓrgano de gestión\n(.*?)\nEnlaces a la normativa", t, flags=re.S)
    if m:
        web, lineas = None, []
        for x in m.group(1).split("\n"):
            k = re.match(r"\[\[(.*?)\]\]\s*(.*)", x)
            if k:
                if k.group(1).startswith("http") and not web:
                    web = k.group(1)
                x = "" if k.group(1).startswith("mailto") else k.group(2)
            if x and not re.match(r"^[TF]:", x) and "@" not in x:  # ni teléfonos ni correos
                lineas.append(x.strip())
        if lineas:
            cp = re.match(r"^(\d{5}) - (.+)$", lineas[-1]) if len(lineas) >= 2 else None
            d["organo"] = {"nombre": lineas[0], "web": web, "direccion": lineas[1] if len(lineas) >= 3 else None,
                           "cp": cp.group(1) if cp else None, "provincia": cp.group(2) if cp else None}
    return d


def _color(c):
    return re.compile(
        r"\bvinos?\s+(?:(?!de\b|con\b|y\b)\w+\s+){0,2}?%ss?\b"
        r"|(?m:^[ \t]*(?:[\d.\-)a-zº]{1,8}[ \t]+)?(?:vinos?[ \t]+)?%ss?\b)"
        r"|\b(?:blancos?|rosados?|tintos?)(?:,| y| o| e)\s+(?:\w+\s+){0,2}?%ss?\b"
        r"|\b%ss?(?:,| y| o)\s+(?:blancos?|rosados?|tintos?)\b" % (c, c, c, c), re.I)


PATRONES = {
    "blanco": (_color("blanco"), 1), "rosado": (_color("(?:rosado|clarete)"), 1), "tinto": (_color("tinto"), 1),
    "espumoso": (re.compile(r"\bvinos?\s+espumosos?\b|\bespumosos?\s+de\s+calidad\b", re.I), 2),
    "generoso": (re.compile(r"\bvinos?\s+de\s+licor\b|\bvinos?\s+generosos?\b", re.I), 2),
    "dulce": (re.compile(r"\buvas?\s+sobremaduradas?\b|\buvas?\s+pasificadas?\b|\bnaturalmente\s+dulces?\b|\bvinos?\s+dulces?\b"
                         r"|\bdulces?\s+naturale?s?\b|\bvendimia\s+tard[ií]a\b", re.I), 2),
}


def tipos_del_pliego(texto):
    t = re.sub(r"[ \t]+", " ", texto)
    return [k for k, (p, minimo) in PATRONES.items() if len(p.findall(t)) >= minimo]


def titulo(t):
    """«ABADÍA RETUERTA, S.A.» → «Abadía Retuerta, S.A.»; lo que ya viene en minúsculas se deja."""
    t = re.sub(r"\s+", " ", re.sub(r"[“”\"«»]", "", t)).strip()
    if t != t.upper():
        return t
    return re.sub(r"\b(De|Del|La|Las|Los|El|Y|E|En)\b", lambda m: m.group(0).lower(),
                  re.sub(r"[^\W\d_]+", lambda m: m.group(0) if re.fullmatch(r"S\.?[AL]\.?U?|SL|SA|DO|DOP|IGP|VT|CRDO|SAT", m.group(0)) else m.group(0).capitalize(), t))


def main():
    carpeta = Path(sys.argv[1])
    fecha = sys.argv[sys.argv.index("--fecha") + 1] if "--fecha" in sys.argv else datetime.date.today().isoformat()
    vitis = leer_vitis(carpeta)
    ruta = Path("data/zonas.json")
    zonas = json.loads(ruta.read_text(encoding="utf-8"))
    n = {"principales": 0, "sin jerarquía": 0, "pliego": 0, "órgano": 0, "tipos": 0, "tipos vacíos": []}
    for z in zonas:
        ig = vitis.get(z.get("expediente_ue"))
        if not ig:
            continue
        fuentes = z["fuentes"]

        def anotar(url, que):
            if not any(f["url"] == url and f["que"] == que for f in fuentes):
                fuentes.append({"url": url, "fecha": fecha, "que": que})

        z["registro_ue"] = ig["registro"]
        roles = dict(ig["vars"])
        if set(roles.values()) == {"P", "S"}:
            for v in z["variedades"]:
                v["rol"] = "principal" if roles.get(v["variedad"]) == "P" else "autorizada"
            z["variedades"].sort(key=lambda u: (u["rol"] != "principal", u["variedad"]))
            z.pop("distingue_principales", None)
            anotar(URL_VITIS, "variedades principales (P) y secundarias (S)")
            n["principales"] += 1
        elif not any(v["rol"] == "principal" for v in z["variedades"]):
            z["distingue_principales"] = False
            anotar(URL_VITIS, "el MAPA marca todas las variedades como principales: el pliego no establece jerarquía")
            n["sin jerarquía"] += 1

        det = leer_detalle(carpeta / "web" / f"{z['expediente_ue']}.html") if (carpeta / "web" / f"{z['expediente_ue']}.html").exists() else {}
        pliego = det.get("pliego") or ig["pliego"]
        txt = carpeta / "pdf" / f"{z['expediente_ue']}.txt"
        leido = txt.exists() and txt.stat().st_size > 1500
        if pliego and leido:
            z["pliego_url"] = pliego
            n["pliego"] += 1
        org = det.get("organo")
        if org and not z.get("consejo_regulador"):
            z["consejo_regulador"] = {k: v for k, v in {"nombre": titulo(org["nombre"]), "web": org["web"], "direccion": org["direccion"],
                                                         "cp": org["cp"], "provincia": org["provincia"]}.items() if v}
            anotar(ig["web_mapa"], "órgano de gestión: nombre, web y dirección postal")
            n["órgano"] += 1
        elif org and z.get("consejo_regulador") and not z["consejo_regulador"].get("direccion") and org["direccion"]:
            z["consejo_regulador"].update({k: v for k, v in {"direccion": org["direccion"], "cp": org["cp"], "provincia": org["provincia"]}.items() if v})
            anotar(ig["web_mapa"], "órgano de gestión: dirección postal")
        if leido:
            detectados = tipos_del_pliego(txt.read_text(encoding="utf-8", errors="replace"))
            if detectados:
                z["tipos_vino"] = [t for t in ORDEN_TIPOS if t in set(z.get("tipos_vino") or []) | set(detectados)]
                anotar(pliego, "pliego de condiciones en vigor; tipos de vino detectados automáticamente en su texto (puede faltar alguno)")
                n["tipos"] += 1
            else:
                n["tipos vacíos"].append(z["id"])
    ruta.write_text(json.dumps(zonas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(n)


if __name__ == "__main__":
    main()
