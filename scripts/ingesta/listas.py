#!/usr/bin/env python3
"""Carga listas de bodegas que no tienen cargador propio en consejos.py. Dos modos:

  python3 -I scripts/ingesta/listas.py navegador <dir>
      <dir>/<zona>.txt con líneas «Nombre|Localidad|dominio web», transcritas del directorio del Consejo leído con navegador.

  python3 -I scripts/ingesta/listas.py csv <dir_csv> <dir_fuentes>
      CSV de candidatos (cabecera común de 11 columnas). Cada fila solo entra si su nombre figura en la fuente oficial descargada,
      guardada en <dir_fuentes>/<sha1(url)[:12]>.txt. El municipio, la web y las marcas, solo si también figuran. Sin dirección.

En los dos modos, una bodega que ya tiene ficha (mismo nombre y misma comunidad autónoma) no se duplica: se le añade la zona.
Volver a ejecutar sustituye lo que este script cargó antes en esas zonas.
"""
import csv, glob, hashlib, html, json, re, sys, unicodedata
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import consejos as c

DIR = c.RAIZ / "data/bodegas"
k = lambda t: re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFD", t.lower()).encode("ascii", "ignore").decode())
FORMA = r",?\s*\b(s\.?\s?c\.?\s?c\.?\s?l|s\.?\s?l\.?\s?u?|s\.?\s?a\.?\s?[tu]?|s\.?\s?c\.?\s?p?|s\.?\s?coop)\.?\s*$"
sin_forma = lambda t: re.sub(FORMA, "", t.strip(), flags=re.I).strip(" ,")
nucleo = lambda t: k(re.sub(r"\b(bodegas?|cellers?|caves?|cavas?|vins|vinos|viticultors|vi[ñn]edos|txakolina|txakoli|i|y|de|del|la|el|les|els|d|l)\b|['’`´]", " ", sin_forma(t), flags=re.I))

# zona de la web, fichero, comunidad, provincia por defecto, nombre del órgano y su web
ZONAS = {
    "bizkaiko-txakolina": ("pais-vasco.json", "País Vasco", "Bizkaia", "https://bizkaikotxakolina.eus/bodegas/"),
    "conca-de-barbera": ("cataluna.json", "Cataluña", "Tarragona", "https://www.doconcadebarbera.com/cellers-de-la-d-o-conca-de-barbera/"),
    "tarragona": ("cataluna.json", "Cataluña", "Tarragona", "https://dotarragona.cat/cellers.php"),
}
ETIQUETAS = {
    "DOP Cangas": ("cangas", "asturias.json", "Principado de Asturias", "Asturias"),
    "DO Getariako Txakolina": ("getariako-txakolina", "pais-vasco.json", "País Vasco", "Gipuzkoa"),
    "DO Arabako Txakolina": ("arabako-txakolina", "pais-vasco.json", "País Vasco", "Álava"),
    "DO Navarra": ("navarra", "navarra.json", "Navarra", "Navarra"),
    "DOP Pago de Arínzano": ("pago-de-arinzano", "navarra.json", "Navarra", "Navarra"),
    "DOP Pago de Otazu": ("pago-de-otazu", "navarra.json", "Navarra", "Navarra"),
    "DO Calatayud": ("calatayud", "aragon.json", "Aragón", "Zaragoza"),
    "DO Campo de Borja": ("campo-de-borja", "aragon.json", "Aragón", "Zaragoza"),
    "DO Cariñena": ("carinena", "aragon.json", "Aragón", "Zaragoza"),
    "DO Somontano": ("somontano", "aragon.json", "Aragón", "Huesca"),
    "DOP Aylés": ("ayles", "aragon.json", "Aragón", "Zaragoza"),
    "DOP Urbezo": ("urbezo", "aragon.json", "Aragón", "Zaragoza"),
    "DO Catalunya": ("cataluna", "cataluna.json", "Cataluña", None),
    "DO Pla de Bages": ("pla-de-bages", "cataluna.json", "Cataluña", "Barcelona"),
    "DO Alicante": ("alicante", "comunitat-valenciana.json", "Comunitat Valenciana", "Alicante"),
    "IGP Castelló": ("castello", "comunitat-valenciana.json", "Comunitat Valenciana", "Castellón"),
    "DO Bullas": ("bullas", "region-de-murcia.json", "Región de Murcia", "Murcia"),
    "DO Yecla": ("yecla", "region-de-murcia.json", "Región de Murcia", "Murcia"),
    "DO Jumilla": ("jumilla", "jumilla.json", "Región de Murcia", "Murcia"),
    "DO Valdepeñas": ("valdepenas", "castilla-la-mancha.json", "Castilla-La Mancha", "Ciudad Real"),
    "DO Méntrida": ("mentrida", "castilla-la-mancha.json", "Castilla-La Mancha", "Toledo"),
    "DO Manchuela": ("manchuela", "castilla-la-mancha.json", "Castilla-La Mancha", None),
    "DOP Campo de la Guardia": ("campo-de-la-guardia", "castilla-la-mancha.json", "Castilla-La Mancha", "Toledo"),
    "DOP Dominio de Valdepusa": ("dominio-de-valdepusa", "castilla-la-mancha.json", "Castilla-La Mancha", "Toledo"),
    "DOP Dehesa del Carrizal": ("dehesa-del-carrizal", "castilla-la-mancha.json", "Castilla-La Mancha", "Ciudad Real"),
    "DOP Finca Élez": ("finca-elez", "castilla-la-mancha.json", "Castilla-La Mancha", "Albacete"),
    "DOP Guijoso": ("guijoso", "castilla-la-mancha.json", "Castilla-La Mancha", "Albacete"),
    "DO Condado de Huelva": ("condado-de-huelva", "andalucia.json", "Andalucía", "Huelva"),
    "DO Málaga": ("malaga", "andalucia.json", "Andalucía", "Málaga"),
    "DO Sierras de Málaga": ("sierras-de-malaga", "andalucia.json", "Andalucía", "Málaga"),
    "DOP Lebrija": ("lebrija", "andalucia.json", "Andalucía", "Sevilla"),
    "DO Binissalem": ("binissalem", "illes-balears.json", "Illes Balears", "Illes Balears"),
    "DO Pla i Llevant": ("pla-i-llevant", "illes-balears.json", "Illes Balears", "Illes Balears"),
    "IGP Illa de Menorca": ("isla-de-menorca", "illes-balears.json", "Illes Balears", "Illes Balears"),
    "DO Lanzarote": ("lanzarote", "canarias.json", "Canarias", "Las Palmas"),
}
# La comunidad sale de la provincia cuando la zona cruza una frontera autonómica (Jumilla, Méntrida)
CCAA_DE = {"Albacete": "Castilla-La Mancha", "Cuenca": "Castilla-La Mancha", "Toledo": "Castilla-La Mancha", "Ciudad Real": "Castilla-La Mancha",
           "Madrid": "Comunidad de Madrid", "Murcia": "Región de Murcia", "Valencia": "Comunitat Valenciana"}
# Empordà, Penedès, Priorat, Montsant, Utiel-Requena, Vinos de Madrid, Ribera del Guadiana y Montilla-Moriles no se toman de CSV: ya se cargan enteros del directorio de su Consejo (consejos.py).
# Zonas que ya tienen cargador propio: del CSV solo entran las bodegas que faltaban de verdad (revisadas a mano, porque el nombre varía)
SOLO = {"DO Jumilla": {"Bodegas Fermín Gilar", "Bodegas Nido de Cuco", "Finca Monastasia", "Ontalba"}}
# Filas que son la misma bodega que una ya cargada con otro nombre
OMITE = {"DO Valdepeñas": {"Bodega Señorío de los Llanos", "Corcovo – J.A. Megía e Hijo", "Félix Solís"}}


class Fichas:
    """Todas las fichas de la web, por fichero, con búsqueda por nombre."""
    def __init__(self):
        self.f = {p.name: json.loads(p.read_text(encoding="utf-8")) for p in sorted(DIR.glob("*.json"))}

    def todas(self):
        return [b for lista in self.f.values() for b in lista]

    def quitar(self, zona, marca):
        """Deshace lo que este script cargó antes en la zona (lo reconoce por la marca en «que» de la fuente)."""
        for nombre, lista in self.f.items():
            for b in lista:
                propias = [q for q in b["fuentes"] if marca in q.get("que", "")]
                if zona in b["zonas"] and propias and len(b["zonas"]) > 1 and len(propias) < len(b["fuentes"]):
                    b["zonas"].remove(zona); b["fuentes"] = [q for q in b["fuentes"] if q not in propias]
            self.f[nombre] = [b for b in lista if not (b["zonas"] == [zona] and all(marca in q.get("que", "") for q in b["fuentes"]))]

    def poner(self, fichero, b):
        zona = b["zonas"][0]
        claves = {nucleo(b["nombre"])} | ({nucleo(b["razon_social"])} if b.get("razon_social") else set())
        claves = {x for x in claves if len(x) >= 2}
        for x in self.todas():
            if x["ccaa"] == b["ccaa"] and claves & ({nucleo(x["nombre"])} | ({nucleo(x["razon_social"])} if x.get("razon_social") else set())):
                if zona in x["zonas"] or any(z.startswith(zona + "--") for z in x["zonas"]):
                    return "ya"
                x["zonas"].append(zona); x["fuentes"] += b["fuentes"]
                return "suma"
        ids = {x["id"] for x in self.todas()}
        base, n = b["id"], 2
        while b["id"] in ids:
            b["id"] = f"{base}-{n}"; n += 1
        self.f.setdefault(fichero, []).append(b)
        return "nueva"

    def guardar(self):
        for nombre, lista in self.f.items():
            (DIR / nombre).write_text(json.dumps(lista, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def navegador(carpeta):
    F = Fichas()
    MARCA = "leído con navegador (listas.py)"
    for zona, (fichero, ccaa, provincia, url) in ZONAS.items():
        ruta = Path(carpeta) / f"{zona}.txt"
        if not ruta.exists():
            continue
        F.quitar(zona, MARCA)
        cuenta = {"nueva": 0, "suma": 0, "ya": 0}
        for l in ruta.read_text(encoding="utf-8").splitlines():
            if l.count("|") != 2:
                continue
            nombre, localidad, dominio = (x.strip() for x in l.split("|"))
            if c._nombre_completo(nombre):
                continue
            b = c._ficha_simple(zona, nombre, localidad or None, provincia, url, sitio=c.web(dominio) if dominio else None, ccaa=ccaa,
                                que=f"directorio de bodegas del Consejo Regulador, {MARCA}; da la localidad, que puede ser un núcleo y no el municipio")
            cuenta[F.poner(fichero, b)] += 1
        print(f"{zona}: {cuenta['nueva']} nuevas, {cuenta['suma']} ya con ficha a las que se añade la zona, {cuenta['ya']} ya estaban")
    F.guardar()


def de_csv(dir_csv, dir_fuentes):
    F = Fichas()
    MARCA = "CSV de candidatos contrastado con la fuente (listas.py)"
    filas = [r for f in sorted(glob.glob(str(Path(dir_csv) / "*.csv"))) for r in csv.DictReader(open(f, encoding="utf-8-sig"))]
    for etiqueta, (zona, fichero, ccaa, provincia) in ETIQUETAS.items():
        propias = [r for r in filas if r["zona"] == etiqueta and r["nombre_comercial"].strip() not in OMITE.get(etiqueta, ())
                   and (etiqueta not in SOLO or r["nombre_comercial"].strip() in SOLO[etiqueta])]
        if not propias:
            continue
        F.quitar(zona, MARCA)
        cuenta, fuera, sin_fuente = {"nueva": 0, "suma": 0, "ya": 0}, [], 0
        for r in propias:
            url = r["url_fuente"].split(";")[0].strip()
            ruta = Path(dir_fuentes) / (hashlib.sha1(url.encode()).hexdigest()[:12] + ".txt")
            if not ruta.exists() or ruta.stat().st_size < 2000:
                sin_fuente += 1; continue
            crudo = ruta.read_text(encoding="utf-8", errors="ignore")
            T = k(html.unescape(re.sub(r"<[^>]+>", " ", crudo)))
            nombre, razon = r["nombre_comercial"].strip(), r["razon_social"].strip()
            if nombre == razon:
                nombre = sin_forma(nombre)
            if not (k(nombre) in T or (razon and k(sin_forma(razon)) in T)) or c._nombre_completo(nombre):
                fuera.append(nombre); continue
            municipio = r["municipio"].strip() if r["municipio"].strip() and k(r["municipio"].split("/")[0]) in T else None
            prov = r["provincia"].strip() or provincia
            dominio = re.sub(r"^https?://(www\.)?", "", r["web"].strip().lower()).strip("/")
            b = c._ficha_simple(zona, nombre, municipio, prov or "Barcelona", url, sitio=c.web(r["web"]) if dominio and dominio in crudo.lower() else None, ccaa=CCAA_DE.get(prov, ccaa),
                                que=f"listado oficial de la zona; {MARCA}")
            if not prov:
                del b["provincia"]  # la DO Catalunya abarca las cuatro provincias y su directorio no dice dónde está cada bodega
            if razon and "razon_social" not in b and k(sin_forma(razon)) in T and re.search(FORMA, razon, flags=re.I):
                b["razon_social"] = razon
            marcas = [m.strip() for m in r["marcas"].split(";") if m.strip() and k(m) in T]
            if marcas:
                b["marcas"] = marcas
            cuenta[F.poner(fichero, b)] += 1
        print(f"{etiqueta}: {len(propias)} filas → {cuenta['nueva']} nuevas, {cuenta['suma']} suman zona, {cuenta['ya']} ya estaban; sin fuente descargada: {sin_fuente}; no figuran en la fuente: {fuera}")
    F.guardar()


if __name__ == "__main__":
    {"navegador": navegador, "csv": de_csv}[sys.argv[1]](*sys.argv[2:])
