# 000A-A — Baseline del repositorio · v1

Fecha: 2026-12-10 | Gate: 000A, apartado A | Estado: INFORME (solo lectura) | Repositorio: pedri77/bodegas-espana

Este informe inventaría el repositorio tal como está en `main`. No modifica ningún archivo existente: es un documento nuevo en `docs/gates/`.
No cubre los apartados B a G del gate (fuentes comerciales, permisos, piloto, economía), que siguen sin ejecutar.

## 1. Identificación

| Dato | Valor |
|---|---|
| Rama | `main` |
| Commit (SHA) | `4f370bc5cbdb326047193fdbc6976d1d94fd05c9` |
| Fecha del commit | 2026-12-10T14:40:17+01:00 |
| Archivos versionados | 411 |
| Sitio publicado | https://pedri77.github.io/bodegas-espana/ |

## 2. Árbol

| Carpeta | Contenido |
|---|---|
| `data/` | Conjunto de datos en JSON: `meta.json`, `zonas.json`, `variedades.json`, `tiendas.json`, `bodegas/` (un fichero por comunidad, más Cava) y `vinos/` (un fichero por zona) |
| `schema/` | `bodegas.schema.v5.json`, esquema JSON único de todo el modelo |
| `scripts/` | `validar-datos.mjs`, `generar-mapa.mjs`, `centros-municipios.mjs` e `ingesta/` (cargadores en Python, uno por fuente) |
| `src/` | Sitio Astro: páginas de portada, zonas, bodegas, variedades e imágenes Open Graph |
| `public/` | `mapa.svg` e `img/zonas/` (dos imágenes WebP por zona) |
| `docs/` | `PRD-BODEGAS-001_v5.md` |
| `.github/workflows/` | `deploy.yml` y `validar-datos.yml` |

## 3. Pipeline, hosting y CI

- **Generación:** Astro 7, sitio estático. `npm run build` ejecuta primero `npm run validar` y después `astro build`.
- **Hosting:** GitHub Pages, con base `/bodegas-espana`. No hay backend, base de datos ni secretos.
- **Despliegue:** `deploy.yml` compila y publica en cada push a `main` (Node 22, `npm ci`).
- **CI:** `validar-datos.yml` ejecuta `npm run validar` en cada pull request que toque `data/`, `schema/` o `scripts/`.
- **Ingesta:** manual. Cada cargador de `scripts/ingesta/` se lanza a mano con `python3 -I`, lee fuentes descargadas fuera del repositorio y reescribe los JSON. No hay planificador.

## 4. Pruebas

- **Lo que existe:** validación de esquema (Ajv 2020) y de integridad referencial (ids duplicados, referencias entre bodegas, zonas, variedades, vinos y tiendas) en `scripts/validar-datos.mjs`.
- **Lo que no existe:** pruebas unitarias de los cargadores, pruebas de extremo a extremo y pruebas de accesibilidad automatizadas. La comprobación visual se hace a mano con Playwright y no está versionada.

## 5. Licencias

| Ámbito | Licencia | Archivo |
|---|---|---|
| Código | MIT | `LICENSE` |
| Datos (`data/`) | ODbL 1.0 para la base y DbCL 1.0 para los contenidos | `LICENSE-DATA` |

La ODbL obliga a compartir igual las bases derivadas. Cualquier dato de precios que entre en `data/` quedaría bajo esa licencia, lo que puede chocar con las condiciones de un feed comercial. Es un motivo para que el observatorio de precios viva fuera de `data/`.

## 6. Modelo de datos e identificadores

Esquema: `schema/bodegas.schema.v5.json` (`$id` público en el sitio). Entidades: `zona, variedad, bodega, vino, tienda, puntuacion, compra, experiencia, fuente`.

- **Identificador:** todas las entidades usan un `slug` con el patrón `^[a-z0-9]+(-{1,2}[a-z0-9]+)*$`. No hay identificadores numéricos ni UUID.
- **Bodega:** `<municipio o zona>-<nombre>`. Es estable mientras no cambie el nombre; el cruce de Cava eliminó 21 ids al unir fichas.
- **Vino:** `<id de bodega>--<nombre>` (longitud máxima observada: 117). No incluye añada ni formato.
- **Subzona:** `<zona>--<subzona>`.
- **Trazabilidad:** cada registro lleva `verificado` y `fuentes[]` (`url`, `fecha`, `que`).
- **Ganchos ya previstos para el comparador:** el esquema define `tienda` (con `afiliacion`), `compra` (`tienda`, `url`, `anada`, `fecha`) y `puntuacion`. Hoy 20 vinos llevan `compra` (enlaces a tienda sin precio, en las zonas Uclés y Vinos de Madrid) y ninguno lleva `puntuaciones`.

Lo que el modelo **no** tiene y el PRD 000 necesita: añada, volumen, GTIN, pack, oferta, observación de precio, permiso por fuente y decisión de coincidencia.

## 7. Inventario funcional

| Entidad | Registros |
|---|---|
| Zonas | 176 (149 principales y 27 subzonas) |
| Zonas principales por figura | DO 70, VT 43, VP 27, VC 7, DOCa 2 |
| Variedades | 192 |
| Bodegas | 3427 |
| Vinos | 2939 (de 520 bodegas) |
| Tiendas | 5 (el-corte-ingles, en-copa-de-balon, vinos-cutanda, bodega-soledad, vinoaceite) |

Cobertura de campos en bodegas: municipio 2975, web 1640, dirección 1395, coordenadas 2752, marcas 633.

Ids de bodega duplicados: 0.

### Denominaciones del piloto (apartado D del gate)

| Denominación | Bodegas con ficha | Vinos en catálogo |
|---|---|---|
| toro | 62 | 0 |
| rioja | 553 | 983 |
| ribera-del-duero | 283 | 13 |
| ribeira-sacra | 59 | 0 |
| rias-baixas | 139 | 6 |

El piloto pide 20 referencias por denominación tomadas del inventario. Hoy solo Rioja las tiene. Las zonas con más catálogo son: rioja (983), penedes (799), navarra (244), terra-alta (215), ribeiro (146), ribera-del-guadiana (124).

## 8. Hashes de los conjuntos de datos (SHA-256)

Calculados sobre el contenido de `main` en el commit indicado.

| Archivo | Registros | Bytes | SHA-256 |
|---|---|---|---|
| `data/bodegas/andalucia.json` | 182 | 149641 | `f9d62c659414d1072b2b91354e1d61783a48ea6b67adf52a12d44d976e4e8b7a` |
| `data/bodegas/aragon.json` | 92 | 78679 | `3642a133a52a534d718b6d33d5cdf2992854ab4925f7c081e1b58cd8680c8095` |
| `data/bodegas/asturias.json` | 8 | 7877 | `55d4ac51e69d16882987acf4a5acc53b295334d35b543e5b871458583f1f1405` |
| `data/bodegas/canarias.json` | 154 | 116412 | `edb0dee0264a1ada2e8e17aec0ed0bed91be9be3ccab13553fd69358341e33cc` |
| `data/bodegas/cantabria.json` | 10 | 6811 | `807aedc779645512068389fe671ede55ccbebc988b09ff6cd53e0aa26a814a4f` |
| `data/bodegas/castilla-la-mancha.json` | 283 | 295695 | `8dc3b4d626838fb1d2988b618291f5c615e463ca2d255c9c0ef48213ee6aa7f8` |
| `data/bodegas/castilla-y-leon.json` | 627 | 753779 | `290b21a2b06756c24072becb3ac00c152188aabfc2909c15de2edb94bfab32c6` |
| `data/bodegas/cataluna.json` | 509 | 457921 | `8aabf25bc0470a9c10c5a5f7dc85f8c56385cebba08ff73b8d81f53248b50daa` |
| `data/bodegas/cava.json` | 117 | 164299 | `e9144c5311687268c60f4ed28d6f9c2a54f7a3353c0a9190ab1dd547b8ae872e` |
| `data/bodegas/comunidad-de-madrid.json` | 45 | 66704 | `3025fc85aed9cbc0c5d2c58c985ef85e51e0bb08e01c467e42f2a4636512c6be` |
| `data/bodegas/comunitat-valenciana.json` | 166 | 162269 | `1eededd15c57d4a0ffc751ef787df1bc5f7ca86282ea84f162be29b638ef6b31` |
| `data/bodegas/extremadura.json` | 21 | 19242 | `a9f71493e8342cd0f164c37e59937f5bec340458465ea116f95aa25ba006360e` |
| `data/bodegas/galicia.json` | 375 | 329906 | `621711b7c044eadc041ce72eb53735b1a5560ec5b52947977b3ccf2a15f33b0d` |
| `data/bodegas/illes-balears.json` | 121 | 86624 | `ae69e7288ea260dc082052d13c1338f9ffe41955690a7b572db578c0b5114357` |
| `data/bodegas/jumilla.json` | 37 | 31096 | `95ba22b9da572374b2c9e78aaf881c8fffcec61ee2c38bb120023c35b15e0abf` |
| `data/bodegas/navarra.json` | 34 | 20660 | `9e20a7d37baab9bd9543e126aaa81f6c1ea35ffe653aac1e285acb2d1c042716` |
| `data/bodegas/pais-vasco.json` | 74 | 61009 | `01354cde8a4af083c58bfa55b36e72e3c53a44288640b4c436846022062e3404` |
| `data/bodegas/region-de-murcia.json` | 19 | 15620 | `75ace344ec07c0ac228fe5a61c0d852183ca8048ab8eddad08f3ab9d8438a136` |
| `data/bodegas/rioja.json` | 553 | 659734 | `5993943342f26eb55f36b6eef8f4010ea727be52e3a1568064f01104c6abcb50` |
| `data/meta.json` | — | 166 | `20466b1f3f3e2366cc4cc4a427dc207dbfca409679b9e829e7af0007c506738a` |
| `data/tiendas.json` | 5 | 974 | `5e059dc2c45247566990c7d3d74abb77a3b8de97e6503516b0a9a8dea11910a1` |
| `data/variedades.json` | 192 | 25909 | `374a77f15fa4c39200990a40fc7d74e3bff48f9b2372ca72354f4a644473959e` |
| `data/vinos/abona.json` | 82 | 50280 | `2c4895956af93d945ea308fd5246e9fee1c53306cde79d4e67a519be0e6d1cbe` |
| `data/vinos/costers-del-segre.json` | 87 | 56021 | `6783ecad29fd029b2904dddf84bb20933ac60b9b1c1b942a49f08bbed4f36fa7` |
| `data/vinos/gran-canaria.json` | 65 | 37673 | `ce1dc6e4831e87a0749251199414a976b782bd879f5b2d2bc0ca791883b839db` |
| `data/vinos/navarra.json` | 244 | 156368 | `7694dc29812d20763817330f77362e30f656eb5241739c70ee8851aa78b60b86` |
| `data/vinos/penedes.json` | 799 | 519281 | `3a55a4e71807edf3aaf2bef4a948f0f2a0495448ede1033d58a608e3b219081f` |
| `data/vinos/pla-de-bages.json` | 29 | 16500 | `bd83d344824e8ee86371e8dc01fc97fb833a417dd6cc285f07d8a9e44e0c95fb` |
| `data/vinos/ribeiro.json` | 146 | 90185 | `8fc54e0e27e9e90517eb859a7407c918fb39a8f9fe4c530369405d598c4dad54` |
| `data/vinos/ribera-del-guadiana.json` | 124 | 71290 | `3a3ece22169a49beba9043d10cc2b21f3e38a6d6f4b5e83625fa1c800ecfd63b` |
| `data/vinos/rioja.json` | 983 | 662631 | `37ce14c60c3c09f5f62b41b293fd9d68bf4b023276d9838bf31c15b494379848` |
| `data/vinos/seleccion-bodegas.json` | 49 | 32041 | `d03b6d1e71bcbd6562665bf51925b5e4d4a82afd14c724f343c1a6780a6846e2` |
| `data/vinos/sin-zona.json` | 1 | 654 | `332ffdcbd82ac9fb04497bff726122bd163face66b20c1bc39aa21f48e6562c2` |
| `data/vinos/tacoronte-acentejo.json` | 92 | 55631 | `5be74b3d964b839a66a27c18f14bf45a2d9662de875bdeb364ea80550d6483bb` |
| `data/vinos/terra-alta.json` | 215 | 150106 | `e844e235974bbb09876de75cfd701b283c4c5eb336bba95e15f8f1145299a451` |
| `data/vinos/ucles.json` | 15 | 13025 | `1fb183d8a4980259e8937100f9a725952125fd03f0543cd7ee93975a4c378070` |
| `data/vinos/vinos-de-madrid.json` | 8 | 7990 | `1b20d06e5a9327992bf5840061b1ef4bce0c0f1c331b0a079c53acfa52408e68` |
| `data/zonas.json` | 176 | 733609 | `562bfb42187be943a5bf7db566d6cee6de8a559940347bdd0e84969d885fda7c` |
| `schema/bodegas.schema.v5.json` | — | 16692 | `776d23664449926d281291743eae068b748de2e683efdf421f678a6163174b32` |

## 9. Riesgos y hallazgos

| # | Hallazgo | Efecto sobre el proyecto de precios |
|---|---|---|
| 1 | El sitio es estático y no hay backend | El histórico y la adquisición diaria necesitan una pieza nueva fuera de GitHub Pages, como ya prevé el PRD |
| 2 | Los vinos no tienen añada, formato ni GTIN | La resolución de identidad (gate 004) no puede apoyarse en el catálogo actual más allá del nivel «vino» |
| 3 | Solo 520 bodegas tienen catálogo y cuatro de las cinco denominaciones del piloto casi no tienen vinos | El piloto debe cambiar de denominaciones o construir antes esos catálogos |
| 4 | Los ids son slugs derivados del nombre | Un cambio de nombre cambia el id; conviene una tabla de alias antes de enlazar ofertas |
| 5 | `data/` está bajo ODbL | Los precios de terceros no deberían entrar en `data/` sin revisar la compatibilidad de licencias |
| 6 | Regla vigente del proyecto: no se cargan precios, notas de cata ni puntuaciones | El PRD 000 la cambia; hace falta una decisión expresa |
| 7 | No hay pruebas de los cargadores ni pruebas de extremo a extremo | El gate 008 parte de cero en este punto |
| 8 | `scripts/ingesta/__pycache__/` tiene dos ficheros `.pyc` versionados | Menor: conviene retirarlos y añadirlos a `.gitignore` |
| 9 | `data/tiendas.json` ya lista cinco tiendas con afiliación desactivada | El registro 001 de 65 fuentes debe sustituirlo o ampliarlo, no duplicarlo |

## 10. Propuesta de integración aislada

- Carpeta nueva `precios/` (o repositorio aparte) para el registro de fuentes, los adaptadores y las observaciones, sin tocar `data/`, `schema/` ni `src/`.
- Enlace con el inventario solo por `id` de bodega y de vino, en lectura.
- La publicación en el sitio, cuando se autorice, como exportación estática versionada que el sitio lee, con interruptor para desactivarla.

## 11. Dictamen del apartado A

Baseline verificado: árbol, commit, esquema, identificadores, pipeline, CI, licencias y hashes quedan registrados. El apartado A no basta para un PASS_BOUNDED del gate 000A: faltan los apartados B a G, que dependen de verificar las fuentes una a una y de permisos que hoy son todos UNKNOWN.
