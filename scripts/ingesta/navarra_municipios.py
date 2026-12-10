"""Completa el municipio y la web de las bodegas de la DO Navarra desde su ficha en navarrawine.com.

Uso: python3 -I scripts/ingesta/navarra_municipios.py <carpeta con las fichas de bodega .html> [--fecha AAAA-MM-DD]
Cada ficha (https://navarrawine.com/bodegas/<slug>/) trae una línea de dirección con el código postal y el municipio, y el enlace
«ACCEDER A LA WEB». Solo se rellena lo que falta; no se cargan teléfono, correo ni la calle.
"""
import html, json, re, sys
from pathlib import Path

carpeta = Path(sys.argv[1])
ruta = Path("data/bodegas/navarra.json")
fichas = json.loads(ruta.read_text(encoding="utf-8"))
MENOR = {"de", "del", "la", "las", "los", "el", "y"}
n_mun = n_web = 0
for b in fichas:
    url = next((f["url"] for f in b["fuentes"] if "navarrawine.com/bodegas/" in f["url"]), None)
    if not url:
        continue
    pagina = carpeta / (url.rstrip("/").split("/")[-1] + ".html")
    if not pagina.exists():
        continue
    s = pagina.read_text(encoding="utf-8", errors="replace")
    x = re.sub(r"<(script|style|nav|header|footer)[^>]*>.*?</\1>", "", s, flags=re.S)
    x = re.sub(r'<a [^>]*href="([^"]+)"[^>]*>', r"\n[[\1]]\n", x)
    L = [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", x)).split("\n") if l.strip()]
    if not b.get("municipio"):
        m = next((re.search(r"\b31\d{3}\b[\s,.\-]*([A-Za-zÀ-ÿ' ]{3,40})\s*(\(|,|$)", l) for l in L if re.search(r"\b31\d{3}\b", l)), None)
        if m and m.group(1).strip().lower() not in ("navarra", "nafarroa"):
            mun = m.group(1).strip()
            if mun.isupper():
                mun = " ".join(w if (i and w in MENOR) else w.capitalize() for i, w in enumerate(mun.lower().split()))
            b["municipio"], b["provincia"] = mun, "Navarra"
            n_mun += 1
    if not b.get("web") and "ACCEDER A LA WEB" in L:
        w = L[L.index("ACCEDER A LA WEB") - 1]
        if w.startswith("[[http") and "navarrawine.com" not in w:
            b["web"] = w[2:-2]
            n_web += 1
ruta.write_text(json.dumps(fichas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"{n_mun} municipios y {n_web} webs completados; siguen sin municipio {sum(1 for b in fichas if not b.get('municipio'))} de {len(fichas)}")
