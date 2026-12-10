# Bodegas de España

Web pública y estática con las zonas vinícolas de España, sus bodegas y sus vinos. Datos abiertos, con fuente en cada registro.

- Documento de producto: [`docs/PRD-BODEGAS-001_v5.md`](docs/PRD-BODEGAS-001_v5.md)
- Esquema de datos: [`schema/bodegas.schema.v5.json`](schema/bodegas.schema.v5.json)

## Puesta en marcha

Requiere Node 22.23.4 o superior.

```bash
npm install
npm run dev        # servidor local
npm run validar    # valida data/ contra el esquema y las referencias
npm run build      # valida y genera dist/
npm run mapa       # regenera el mapa de comunidades (solo si cambia la geometría)
```

## Publicar en GitHub Pages

1. Crea el repositorio público `pedri77/bodegas-espana` y sube este contenido a la rama `main`.
2. En el repositorio: Settings → Pages → Source: **GitHub Actions**.
3. Cada push a `main` valida los datos, construye y despliega.

Si el repositorio se llama de otra forma o usas dominio propio, cambia `site` y `base` en `astro.config.mjs` y `REPO` en `src/lib/datos.js`.

## Estructura

```
data/
  meta.json                  licencia y atribución
  tiendas.json               tiendas y configuración de afiliación
  zonas.json                 zonas y subzonas
  variedades.json            uvas y sinónimos
  bodegas/<ccaa>.json        bodegas por comunidad
  vinos/<zona>.json          vinos por zona (sin-zona.json para los que no tienen)
schema/bodegas.schema.v5.json
scripts/validar-datos.mjs
src/lib/datos.js             carga e índices
src/pages/                   index, zonas, variedades, bodegas, calidad, datos
.github/workflows/           deploy.yml, validar-datos.yml
```

## Añadir datos

1. Edita o crea el JSON correspondiente en `data/`.
2. Todo registro lleva `fuentes` (URL y fecha). Sin fuente, `verificado: false`.
3. Una puntuación de Parker o Peñín necesita añada y URL pública.
4. Un enlace de compra se guarda limpio, sin código de afiliado, y su tienda debe existir en `data/tiendas.json`.
5. Una experiencia de bodega necesita al menos una fuente.
6. `npm run validar` antes de abrir el pull request.

## Actualizar zonas y variedades desde el MAPA

Requiere `python3` y `pdftotext` (poppler-utils).

```bash
curl -o igs.pdf "https://www.mapa.gob.es/es/dam/jcr:fdf0c8b7-f92c-404b-ba48-0868c79cb514/04_igs_por_ccaa.pdf"
curl -o vitis.pdf "https://www.mapa.gob.es/es/dam/jcr:0249fe88-d47a-45eb-b3ac-9e902068ce39/top_vitis.pdf"
pdftotext -layout igs.pdf igs.txt
pdftotext -layout vitis.pdf vitis.txt
python3 scripts/ingesta/mapa.py igs.txt vitis.txt
npm run validar
```

Para las cifras de cada DOP (bodegas inscritas, hectáreas y viticultores):

```bash
curl -o dops.pdf "https://www.mapa.gob.es/es/dam/jcr:2a49b727-24c9-4d11-aec6-3a6f44dc3b9e/Informe%20DOPs%202023_2024.pdf"
pdftotext -layout dops.pdf dops.txt
python3 scripts/ingesta/mapa_cifras.py dops.txt --campana 2023/2024
```

El script fusiona sin pisar lo curado a mano: respeta las uvas marcadas como `principal`, las subzonas y las fuentes existentes. Revisa el diff y los avisos antes de hacer commit.

## Afiliación

Ninguna tienda tiene afiliación activa. Para activarla, en `data/tiendas.json`:

```json
"afiliacion": { "activa": true, "red": "<red>", "parametro": "<parametro>", "valor": "<tu-codigo>" }
```

Todos los enlaces de esa tienda pasan a llevar el parámetro, la etiqueta "afiliado" y `rel="sponsored nofollow"`.

## Estado

Pasos 1 a 4 del plan hechos: repositorio, registro oficial, DO Uclés y diseño de las fichas de zona y bodega.

- Zonas: las 149 del registro del MAPA (106 DOP y 43 IGP, actualizado a 2 de julio de 2026), más 10 subzonas curadas a mano.
- Variedades: 192, con sinónimos por comunidad y su relación con cada zona (documento del MAPA de 9 de julio de 2026).
- Cifras oficiales en 100 de las 106 DOP (campaña 2023/2024): suman 4.362 bodegas inscritas, que es el objetivo de cobertura. Las 6 DOP restantes no traen datos en el informe.
- Bodegas: 3.427 con ficha y 2.939 vinos. Cantabria: 10 bodegas de los vinos de la tierra Costa de Cantabria (6) y Liébana (4), del registro público de operadores de ODECA, consultado con navegador; solo sociedades, los cinco titulares que son personas físicas quedan fuera. Aragón: 18 bodegas de sus cinco vinos de la tierra (Bajo Aragón 11, Ribera del Gállego-Cinco Villas 4, Ribera del Jiloca 1, Valdejalón 1 y Valle del Cinca 1), del directorio oficial de la campaña 2024/2025; el robots.txt de aragon.es excluye la carpeta de documentos, así que el PDF lo descargó el titular del proyecto y la lista se copió a mano (`scripts/ingesta/aragon_vt.py`). Andalucía no publica listado de bodegas por vino de la tierra: se cargan solo las 5 que declaran la mención en su propia web, comprobada una a una (`scripts/ingesta/andalucia_vt.py`); las que solo constan en guías, tiendas o cartas de terceros quedan pendientes. Castilla, Castilla y León y Extremadura no tienen listado público de bodegas (222, 154 y 80 declaradas): una lista de nombres tomada de una guía comercial no se usa como fuente; solo se añade la zona a las bodegas ya fichadas cuya propia web nombra la mención (3 en Castilla y León, `scripts/ingesta/castilla_y_leon_vt.py`). 3 Riberas (Navarra): las 7 bodegas de la web de su asociación (`scripts/ingesta/tres_riberas.py`). Municipio completado en 9 bodegas de la DO Navarra desde su ficha en navarrawine.com (`scripts/ingesta/navarra_municipios.py`). Murcia y Valles de Sadacia siguen sin listado público. Web y municipio: `scripts/ingesta/completar_desde_ficha.py` relee la ficha individual de cada bodega en la web de su Consejo (657 fichas) y la web propia de las bodegas sin municipio (103): 103 webs y 41 municipios más. Solo acepta un municipio que exista en la provincia del código postal y descarta enlaces y direcciones que se repiten en varias fichas (son del Consejo). Las fichas de Rioja, Ribera del Duero, Ribeiro, Ribeira Sacra, Priorat y Montsant no publican la web de la bodega. Cifras oficiales de 36 vinos de la tierra (campaña 2024/2025, estadísticas de IGP del MAPA): suman 686 bodegas declaradas (`scripts/ingesta/cifras_igp.py`). Illes Balears: 93 bodegas nuevas desde el directorio oficial del Govern (illesbalearsqualitat.es), que cubre los vinos de la tierra Mallorca, Illes Balears, Ibiza, Formentera, Isla de Menorca y Serra de Tramuntana-Costa Nord y las DO Binissalem y Pla i Llevant (`scripts/ingesta/baleares_iqua.py`). Vinos de Terra Alta: 215 de 43 bodegas, del catálogo en PDF del Consejo, con tipo, mención y uvas (`scripts/ingesta/vinos_terra_alta.py`). Sin catálogo útil: Montsant (fichas de vino sin bodega ni tipo) y Jumilla (el contenido no está en la página). Últimas zonas: Almansa (10 de 11, sin municipio), Binissalem (9), Ycoden-Daute-Isora (5, solo el nombre) y Mondéjar (2), con `scripts/ingesta/consejos_pendientes.py`. Cruce de Cava: 21 bodegas que tenían dos fichas en la misma comunidad quedan en una (`scripts/ingesta/cruce_cava.py`). Geocodificación: Nominatim dejó de responder y las direcciones pendientes se consultaron en CartoCiudad (IGN, CC BY 4.0), que situó 99 más; el resto son parajes, polígonos y carreteras que ningún geocodificador resuelve y siguen en el centro del municipio. Siguen sin bodegas Campo de Calatrava, La Gomera, Lebrija, Manzanilla y Sierra de Salamanca, por falta de directorio público. Catálogos de vinos de los Consejos: Penedès (799, del buscador público), Navarra (244, con uvas, de las fichas de vino) y Pla de Bages (29; solo los que indican el tipo en el nombre). El catálogo de Priorat está vacío y Rueda, Valdeorras y Cigales no publican catálogo, solo textos descriptivos. 158 zonas y subzonas tienen ya una descripción propia resumida del pliego (Rioja desde el PDF de su Consejo; faltan Bailén, Castilla y Villaviciosa de Córdoba, cuyos pliegos no describen el medio, y Ribera del Queiles, sin pliego localizado) (`scripts/ingesta/descripciones_zona.py`). Últimas zonas: Gran Canaria (21 bodegas y 65 vinos, de la página de vinos del Consejo) y El Hierro (14, leído con navegador). Sierra de Salamanca tiene la web en construcción y no hay fuente. Los catálogos de vinos de Penedès, Priorat y Pla de Bages son buscadores que solo responden con navegador. Antes: Tacoronte-Acentejo (28), La Palma (15) e Islas Canarias (6). Vinos nuevos: Costers del Segre (87, con uvas), Tacoronte-Acentejo (92) y Abona (82), de las fichas de bodega de cada Consejo. Gran Canaria, El Hierro y Sierra de Salamanca tienen el directorio en páginas que solo se leen con navegador y siguen pendientes. Antes: Alicante (46, del listado de certificadas), Costers del Segre (33), Valle de la Orotava (17), Alella (13), Abona (12), Valle de Güímar (10), Ribera del Júcar (9) y los 18 vinos de pago que faltaban. La Gomera no se carga porque su robots.txt solo admite a Google y Bing; Ycoden-Daute-Isora no responde. Antes: Valencia (45, del listado de bodegas certificadas del Consejo) y Granada (18); Terras do Navia tiene cinco elaboradores, todos personas físicas, y no se publican. Antes: Sierras de Málaga y Málaga (51), Manchuela (29), Lanzarote (28), Condado de Huelva (18), Méntrida (17), Valdepeñas (15 más), Bullas, Castelló, Pla i Llevant, Menorca, Yecla, cinco pagos de Castilla-La Mancha y 4 más de Jumilla. Antes: DO Catalunya (88), los tres txakolis (74), Conca de Barberà (31), Tarragona (25), Pla de Bages (17), Campo de Borja (17), Calatayud (12), Cangas (8), Aylés y Urbezo, con `scripts/ingesta/listas.py`. Antes: Utiel-Requena (70, de los listados en PDF del Consejo), Montilla-Moriles (43, con navegador) y Terra Alta (43, del catálogo de vinos del Consejo, sin municipio). Antes: Montsant (49) y Valtiendas (9), leídas con navegador; Barbanza e Iria (4), Betanzos (3), Ribeiras do Morrazo (6), Val do Miño-Ourense (1) y 23 bodegas más de Rías Baixas, Ribeiro, Valdeorras y Monterrei, de CSV contrastados con la fuente oficial. Antes: Priorat (114), Jerez (62, del listado común con Manzanilla), Empordà (38), Valles de Benavente (4) y los tres vinos de pago de Castilla y León. Antes: Jumilla (33 de 41), Somontano (24 de 27), Navarra (24 de 83, sin municipio) y Valdepeñas (4 de 12). Castilla y León suma Cigales. León. Cebreros y Arribes. de las fichas de sus Consejos. 49 de ellos proceden de la web de ocho bodegas (Emilio Moro, Pago de Carraovejas, Marqués de Riscal en Rueda, José Pariente, Cuatro Rayas, Freixenet y Martín Códax), con sus uvas. Bierzo (59 de 72, de las fichas del Consejo) y Arlanza (27, del listado del Consejo) son las últimas zonas cargadas.
- Vinos: Ribeiro aporta 146 tipos de vino certificados de 52 bodegas (categorías, no marcas). Rueda tiene marcas en 69 bodegas y dirección en 52, de las fichas del Consejo.
- Detalle de Rioja: Rioja aporta 983 vinos de 154 bodegas, con tipo, mención de crianza y uvas, del directorio del Consejo Regulador (que muestra como máximo 1.000).
- Uvas principales en 29 de las 149 zonas, cada una con su fuente. Uclés completa (4, con 16 vinos, enlaces de compra y experiencias) y Vinos de Madrid completa (45, en ficha básica: dirección, web y marcas, del listado oficial del Consejo Regulador).
- Subzona Arganda: 11 de sus 22 bodegas tienen experiencias (fuente: Madrid Enoturismo) y Vinícola de Arganda tiene sus 8 vinos con uvas, barrica, premios y tienda.
- Rueda: 74 bodegas del listado del Consejo, con visitas y tienda propia cuando las declara. Monterrei: 23 de las 30 inscritas (las otras 7 son titulares personas físicas y no se cargan). Ribera del Guadiana: 21 bodegas certificadas con 124 vinos (tipo y crianza; faltan las uvas). Se recargan con `scripts/ingesta/consejos.py`.
- Galicia: Rías Baixas (133 de 177, por subzona y con marcas), Ribeiro (88 de 88), Ribeira Sacra (59 de 98, por subzona, con marcas y coordenadas), Valdeorras (35 de 41) y Monterrei (23 de 29).
- Toro: 63 de 63, solo nombre y municipio. El listado procede de un asistente de IA que cita la página del Consejo, de acceso restringido; no se ha podido comprobar y las fichas figuran como no verificadas.
- Rioja: 553 de 752, por zona (Rioja Alta, Rioja Alavesa y Rioja Oriental), con web, coordenadas y experiencias, del directorio del Consejo Regulador.
- Ribera del Duero: 283, con marcas y servicios declarados por cada bodega. El Consejo lista más sociedades (302) que las 249 bodegas del informe del MAPA.
- La Mancha: 185 de 209, solo nombre y municipio, de los listados en PDF del Consejo por provincia.
- Cava: 142 de 343 (las que tienen ficha pública), por zona. Cuatro ya tenían ficha por Rioja o Ribera del Guadiana y ahora figuran en las dos denominaciones.
- Una bodega inscrita en dos denominaciones tiene una sola ficha con las dos zonas.
- Sin cargar por ahora: los Vinos de la Tierra de Jaén.
- Límites conocidos de los vinos (crianza sin deducir, porcentajes por añada, denominación asignada, fuentes contradictorias): ver «Criterios de carga de vinos y límites conocidos» en `docs/PRD-BODEGAS-001_v5.md`.
- Bierzo: 53 de las 59 bodegas figuran en el listado de operadores certificados del Consejo; las otras 6 van como no verificadas.
- Las bodegas de Madrid se recargan con `scripts/ingesta/vinos_de_madrid.py` a partir de la memoria anual del Consejo.

Límites conocidos de los datos:

- El MAPA lista las uvas autorizadas, no cuáles son las principales. Solo las zonas curadas a mano distinguen `principal`.
- La mayoría de zonas no tiene aún provincias, tipos de vino, coordenadas ni subzonas.
- Las comunidades de la DO Cava están puestas a mano y sin fuente.

- Portada: mapa de comunidades autónomas que filtra las zonas, filtro por figura de calidad y buscador de zonas, uvas (con sinónimos), bodegas y vinos.

Decisiones de la portada, recogidas en el PRD:

- El mapa es un SVG generado en el build con las comunidades autónomas, no MapLibre con el polígono de cada zona. La cartografía de zonas del MAPA solo se descarga a mano (tiene captcha): https://www.mapa.gob.es/es/cartografia-y-sig/ide/descargas/alimentacion/vinos. Con ese fichero en `data/geo/` se puede pasar al mapa por zonas.
- El buscador es propio (`/buscar.json` más un script en la portada), no Pagefind. Con unas 350 entradas basta; conviene revisarlo cuando haya miles de bodegas.

Pendiente: mapa por zonas y carga de bodegas zona a zona. La lista de Uclés cuadra con el dato oficial: 4 bodegas inscritas en la campaña 2023/2024 (informe de DOP del MAPA).

## Licencias

- Geometría del mapa: Instituto Geográfico Nacional, a través de es-atlas.
- Código: MIT ([`LICENSE`](LICENSE)).
- Datos: ODbL 1.0 ([`LICENSE-DATA`](LICENSE-DATA)). Contiene datos de © colaboradores de OpenStreetMap.
