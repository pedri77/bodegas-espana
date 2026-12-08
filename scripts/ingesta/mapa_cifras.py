#!/usr/bin/env python3
"""Añade a cada DOP sus cifras oficiales: bodegas inscritas, hectáreas y viticultores.

Uso:
  pdftotext -layout "Informe DOPs 2023_2024.pdf" dops.txt
  python3 scripts/ingesta/mapa_cifras.py dops.txt --campana 2023/2024 [--fecha AAAA-MM-DD]

Fuente: https://www.mapa.gob.es/es/dam/jcr:2a49b727-24c9-4d11-aec6-3a6f44dc3b9e/Informe%20DOPs%202023_2024.pdf
Solo cubre DOP (el informe de IGP es otro documento).
"""
import json, re, sys, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mapa import slug_zona, RAIZ

URL = "https://www.mapa.gob.es/es/dam/jcr:2a49b727-24c9-4d11-aec6-3a6f44dc3b9e/Informe%20DOPs%202023_2024.pdf"
# Nombres del informe que no dan el mismo slug que el registro.
ALIAS = {}


def num(t):
    return float(t.replace(".", "").replace(",", "."))


def seccion(lineas, inicio, fin):
    a = next(i for i, l in enumerate(lineas) if l.strip().startswith(inicio) and "...." not in l)
    b = next(i for i, l in enumerate(lineas) if i > a and l.strip().startswith(fin) and "...." not in l)
    return lineas[a:b]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    campana, fecha = opt("--campana", "2023/2024"), opt("--fecha", datetime.date.today().isoformat())
    lineas = Path(args[0]).read_text(encoding="utf-8").splitlines()
    zonas = json.loads((RAIZ / "data/zonas.json").read_text(encoding="utf-8"))
    por_id = {z["id"]: z for z in zonas}
    cifras, avisos = {}, []

    def zona_de(nombre):
        zid = slug_zona(nombre)
        zid = ALIAS.get(zid, zid)
        if zid not in por_id:
            # el informe abrevia algunos nombres: se acepta un prefijo si es único
            cand = [k for k in por_id if k.startswith(zid) or zid.startswith(k)]
            zid = cand[0] if len(cand) == 1 else None
        if zid is None:
            avisos.append(f"DOP del informe que no está en data/: {nombre}")
        return zid

    def recorrer(inicio, fin, patron_fila, patron_cifras):
        """Filas normales en una línea; si el nombre de la DOP se parte, sus cifras están en las dos líneas siguientes."""
        sec = seccion(lineas, inicio, fin)
        for i, l in enumerate(sec):
            m = re.match(patron_fila, l)
            if m:
                yield m.group(1).strip(), [m.groups()[1:]], False
            elif re.match(r"^\s*DOP \S", l) and not re.search(r"\d\s*$|-\s*$", l):
                nombre = re.sub(r"\s*/\s*$", "", l.strip()[4:])
                hallados = [g for k in sec[i + 1:i + 3] if not k.strip().startswith("DOP ") for g in re.findall(patron_cifras, k)]
                if hallados:
                    yield nombre, hallados, True

    for nombre, g, _ in recorrer("2. Superficie de viñedo", "3. Número de bodegas",
                              r"^\s*DOP (.+?)\s{2,}([\d.]+,\d\d)\s+([\d.]+)\s*$", r"([\d.]+,\d\d)\s+([\d.]+)\s*$"):
        if zid := zona_de(nombre):
            cifras.setdefault(zid, {}).update(hectareas=num(g[0][0]), viticultores=int(g[0][1].replace(".", "")))
    for nombre, g, partida in recorrer("3. Número de bodegas", "4. Volumen de vino calificado",
                              r"^\s*DOP (.+?)\s{2,}(\d[\d.]*)\s+(\d[\d.]*)\s+(\d[\d.]*)\s*$", r"(?:^|\s{2,})(\d[\d.]*)(?=\s{2,}|\s*$)"):
        n = [int(x.replace(".", "")) for t in g for x in (t if isinstance(t, tuple) else (t,))]
        if len(n) == 3 and (zid := zona_de(nombre)):
            # fila normal: no embotelladoras, embotelladoras, total; fila partida: el total va primero
            resto, total = (n[1:], n[0]) if partida else (n[:2], n[2])
            if sum(resto) == total:
                cifras.setdefault(zid, {}).update(bodegas_no_embotelladoras=resto[0], bodegas_embotelladoras=resto[1], bodegas_inscritas=total)
            else:
                avisos.append(f"cifras de bodegas incoherentes: {nombre} {n}")

    for zid, c in cifras.items():
        z = por_id[zid]
        z["cifras"] = {"campana": campana, **c}
        z["fuentes"] = [f for f in z["fuentes"] if f["url"] != URL] + [{"url": URL, "fecha": fecha, "que": f"bodegas, superficie y viticultores, campaña {campana}"}]
    (RAIZ / "data/zonas.json").write_text(json.dumps(zonas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    dop = [z for z in zonas if z["sello_ue"] == "DOP" and not z.get("zona_padre")]
    print(f"DOP con cifras: {len(cifras)} de {len(dop)}")
    print(f"Bodegas inscritas en total: {sum(c.get('bodegas_inscritas', 0) for c in cifras.values())}")
    for z in dop:
        if z["id"] not in cifras:
            avisos.append(f"DOP sin cifras en el informe: {z['nombre']}")
    for a in sorted(set(avisos)):
        print("AVISO", a)


if __name__ == "__main__":
    main()
