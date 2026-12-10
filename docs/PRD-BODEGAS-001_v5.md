# PRD-BODEGAS-001 · Bodegas de España

| Campo | Valor |
|---|---|
| ID | PRD-BODEGAS-001 |
| Versión | v5 (borrador) |
| Fecha | 2026-12-08 |
| Autor | David Moya García |
| Estado | Pendiente de revisión |
| Repositorio previsto | `github.com/pedri77/bodegas-espana` (nombre por confirmar) |
| Documentos asociados | `schema/bodegas.schema.v5.json`, datos en `data/`, prototipo en lienzo |

### Cambios de v4 a v5

| Cambio | Efecto |
|---|---|
| DO Vinos de Madrid cargada: 45 bodegas en sus cuatro subzonas, del listado oficial del Consejo Regulador | RC-10 cumplido; 49 bodegas con ficha |
| Marcas comerciales por bodega | Campo `marcas`, esquema v5, buscables desde la portada |
| Subzona Arganda en profundidad: experiencias de 11 de sus 22 bodegas y los 8 vinos de Vinícola de Arganda | Primer caso de zona con experiencias de una ruta del vino |
| Meses de barrica por vino | Campo `barrica_meses`; la mención de crianza solo se rellena si la declara la bodega |
| Rueda (74), Monterrei (23) y Ribera del Guadiana (21, con 124 vinos) desde las webs de sus Consejos | 167 bodegas con ficha, un 3,8 % de las 4.362 |
| Rías Baixas (133), Ribeiro (88) y Valdeorras (35), con las cinco subzonas de Rías Baixas | 423 bodegas con ficha, un 9,7 % de las 4.362 |
| Ribeira Sacra (59, con sus cinco subzonas) y Toro (63, de un asistente de IA y sin verificar) | 545 bodegas con ficha, un 12,5 % de las 4.362 |
| Rioja (553), Ribera del Duero (283), La Mancha (185) y Cava (142), con subzonas de Rioja y Cava | 1.704 bodegas con ficha, un 39 % de las 4.362 |
| 983 vinos de Rioja y uvas principales en 29 zonas | 1.131 vinos en total |
| Nueva mención de crianza `sin-mencion` | La categoría «Genérico» de Rioja no equivale a «joven»: es vino sin mención de envejecimiento |
| Una bodega inscrita en dos denominaciones tiene una sola ficha con varias zonas | La ingesta añade la zona a la ficha existente en vez de duplicarla |
| Dirección y coordenadas también en bodegas que anuncian visitas en el directorio de su Consejo | Son establecimientos abiertos al público; el resto sigue la regla de sociedades y cooperativas |
| El municipio de la bodega pasa a ser opcional | Solo se guarda si la fuente lo da sin ambigüedad; una parroquia no se convierte en municipio |
| Datos de zona desde el MAPA | Uvas principales y secundarias, pliego en vigor, fecha de registro en la UE y órgano de gestión salen del documento de variedades y de la ficha de cada IG en mapa.gob.es. Donde el MAPA marca todas las uvas como principales no hay jerarquía y la ficha lo dice (`distingue_principales: false`) |
| Tipos de vino leídos del pliego | Detección automática con patrones estrictos sobre el texto del pliego; la ficha avisa de que puede faltar alguno. No se copian las descripciones organolépticas |
| Bodega de un vino de pago | Cada pago es una sola finca con su bodega (art. 24 de la Ley 24/2003): si no hay otra fuente que la nombre, la ficha lleva el nombre del pago y el municipio de la zona delimitada en el pliego |
| Vinos desde la ficha de bodega del Consejo | Donde el Consejo da «marca: tipos» (Abona, Tacoronte-Acentejo), cada combinación de marca y tipo es un vino y la fuente lo dice; donde da ficha de vino (Costers del Segre) se toman nombre, tipo y uvas. Nunca la nota de cata |
| Límites encontrados en las fuentes | Nominatim corta tras unos cientos de consultas (se geocodifica en tandas); La Gomera y vinomalaga.com excluyen robots; dotoro.com pide contraseña; eAmbrosia y la cartografía del MAPA no se pueden leer sin navegador o captcha. En todos los casos se respeta y se anota |
| Coordenadas aproximadas por geocodificación | Las bodegas sin coordenadas de origen se sitúan con Nominatim (OpenStreetMap, ODbL): por su dirección publicada si Nominatim reconoce la vía, y si no por el centro de su localidad. La ficha lo dice y no publica `geo` cuando solo es la localidad |
| Ficha de bodega sin huecos | Cuando faltan datos propios, la ficha muestra los de su denominación (rotulados como de la zona) y un bloque «Lo que aún no sabemos» con lo que falta y por qué |
| Imagen para compartir por ficha | PNG de 1200×630 generado en el build con sharp, sin servicios externos; añade unos 3 minutos al build y 100 MB al sitio |
| Mapa de situación en fichero aparte | Las fichas citan `public/mapa.svg` con `<use>` en vez de incrustar 90 KB de trazados por página |
| Regla de privacidad en la ingesta | No se cargan teléfonos, correos ni nombres de personas físicas (apartado 8) |

### Cambios de v3 a v4

| Cambio | Efecto |
|---|---|
| La web deja de ser solo informativa: enlaces de compra preparados para afiliación | Nuevo apartado 7 bis, RF-14, entidad `tienda` y campo `compra` en el vino |
| Experiencias en bodega (visita, cata, restaurante, alojamiento, tienda, eventos) | RF-15, campo `experiencias` en la bodega, filtro en el índice de bodegas |
| Premios con añada | Campo `anada` en `premios` |
| Aviso de edad en el pie | Apartado 7 bis |

### Cambios de v2 a v3

| Cambio | Efecto |
|---|---|
| Registro oficial cargado: 149 zonas (106 DOP y 43 IGP, MAPA a 2 de julio de 2026) | RC-01 cumplido; las cifras de 2022 quedan sustituidas |
| 192 variedades con sinónimos y su relación con cada zona | RC-06 cumplido; RC-05 a medias (apartado 5.2) |
| Cifras oficiales por DOP (bodegas inscritas, hectáreas, viticultores) | Campo `cifras` en la zona, esquema v3, objetivo de cobertura real |
| DO Uclés completa: 4 bodegas | RC-10 cumplido en su primera parte |
| Portada con mapa de comunidades y buscador propio | Apartados 10 y 11 actualizados; se aparta de MapLibre y Pagefind |
| Fichas de zona y bodega con el diseño aprobado | RF-03 y RF-05 hechos |

### Cambios de v1 a v2

| Decisión | Efecto |
|---|---|
| Licencia de datos: ODbL con OpenStreetMap | Apartado 8 cerrado, atribución obligatoria |
| Entran todas las bodegas, también las de vino sin DO ni IGP | RC-08 y campo `figura` del vino con valor `sin-ig` |
| Puntuaciones de Parker y Peñín | Nuevo eje de calidad (apartado 7), campo `puntuaciones` en el vino, RF-13 |
| Finca La Estacada (Tarancón) como primera ficha de prueba | RC-10 y registro en la semilla |

## 1. Resumen

Web pública y estática, alojada en GitHub Pages, que reúne todas las zonas vinícolas de España, sus bodegas y sus vinos, con la variedad de uva, el tipo de vino y la calidad oficial de cada uno. Los datos viven en el propio repositorio como ficheros JSON abiertos y cada registro declara su fuente.

## 2. Problema

- No existe un listado abierto y completo de bodegas españolas con sus vinos.
- Las webs actuales cubren bien las zonas famosas y mal el resto: subzonas, Vinos de la Tierra, uvas minoritarias y bodegas pequeñas quedan fuera.
- La "calidad" suele depender de puntuaciones privadas que no se pueden reutilizar.

## 3. Objetivos y no objetivos

**Objetivos**

1. Cubrir el 100 % de las figuras de calidad oficiales (DOP e IGP) y sus subzonas.
2. Dar a cada zona su perfil completo de uvas, no solo la uva más conocida.
3. Tener una ficha por bodega con sus vinos, tipo, crianza y variedades.
4. Expresar la calidad con clasificaciones oficiales, premios públicos y puntuaciones de Parker y Peñín con fuente.
5. Que cualquier dato sea trazable a una fuente y corregible por pull request.
6. Decir dónde se compra cada vino y qué experiencias ofrece cada bodega, con la afiliación preparada pero separada de la información.

**No objetivos (v1)**

- Venta directa de vino desde la web y publicación de precios.
- Fotos de botellas tomadas de tiendas o bodegas sin permiso.
- Copia en bloque de bases de datos de guías o de valoraciones de usuarios (Vivino).
- Cuentas de usuario, comentarios o valoraciones.
- Bodegas de fuera de España.

## 4. Usuarios

| Perfil | Qué busca |
|---|---|
| Aficionado | Qué se hace en una zona, qué uvas, qué bodegas visitar |
| Viajero | Bodegas cerca de un lugar y cómo contactar |
| Profesional (hostelería, tienda) | Localizar productores por uva, tipo y crianza |
| Bodega | Verse bien representada y poder corregir su ficha |

## 5. Requisito de cobertura (crítico)

La revisión del prototipo detectó huecos de cobertura. Este apartado los convierte en requisitos verificables.

### 5.1 Universo de zonas

- **RC-01.** La web carga todas las DOP y todas las IGP de vino del registro oficial del MAPA. **Hecho:** 149 zonas (106 DOP y 43 IGP) a 2 de julio de 2026. El número se toma del listado vivo del MAPA en cada actualización (`scripts/ingesta/mapa.py`), no se fija en código.
- **RC-02.** Cada zona con subzonas oficiales las lleva como registros hijos. Casos obligatorios de prueba:
  - Vinos de Madrid: Arganda, Navalcarnero, San Martín de Valdeiglesias, El Molar.
  - Ribera del Guadiana: Tierra de Barros, Matanegra, Ribera Alta, Ribera Baja (Badajoz), Cañamero y Montánchez (Cáceres).
- **RC-03.** Los Vinos de la Tierra aparecen en el mapa con el mismo rango visual que una DO. Caso de prueba: Jaén (Bailén, Torreperogil, Sierra Sur de Jaén).
- **RC-04.** Ninguna comunidad autónoma con viñedo queda sin zonas ni bodegas.

### 5.2 Diversidad de uvas

- **RC-05.** Cada zona lista todas sus variedades autorizadas, con rol (`principal`, `autorizada`) y color. Casos de prueba:
  - Galicia: Godello en Valdeorras, Treixadura en Ribeiro, Albariño en Rías Baixas, Mencía en Ribeira Sacra, y las cinco DO presentes (Rías Baixas, Ribeiro, Ribeira Sacra, Valdeorras, Monterrei).
  - Madrid: Malvar y Tinto Fino en Arganda; Albillo Real y Garnacha en San Martín.
  - Jaén: Molinera de Bailén.
  - Rueda con Verdejo y Toro con Tinta de Toro visibles sin tener que tocar el mapa.
- **Estado de RC-05:** el MAPA publica las uvas autorizadas por zona, no cuáles son las principales. El rol `principal` solo está marcado en las zonas curadas a mano; completarlo exige leer cada pliego de condiciones.
- **RC-06.** Las sinonimias se resuelven: Tempranillo, Tinto Fino, Cencibel, Tinta de Toro, Tinta del País y Ull de Llebre son una misma variedad con nombres locales. Buscar cualquiera lleva a la misma ficha.

### 5.3 Bodegas

- **RC-07.** Toda bodega inscrita en un Consejo Regulador tiene ficha. Objetivo: 4.362 bodegas inscritas en las 100 DOP con datos (MAPA, campaña 2023/2024). Las otras 6 DOP no traen cifras en el informe. Estado: 1.704 bodegas con ficha en 15 zonas (Uclés, Vinos de Madrid, Ribeiro y Toro completas, esta última sin verificar; el resto parciales: Rioja, Ribera del Duero, La Mancha, Cava, Rueda, Rías Baixas, Ribeira Sacra, Valdeorras, Monterrei y Ribera del Guadiana).
- **RC-08.** Entran todas las bodegas, también las que solo elaboran vino sin DO ni IGP. Llegan por OpenStreetMap, Wikidata o alta manual, y sus vinos llevan `figura: sin-ig`.
- **RC-09.** Cada ficha declara su nivel de detalle (`basico`, `medio`, `completo`) y la web lo muestra, para que una ficha pobre se vea como pendiente y no como bodega menor.
- **RC-10.** Caso de prueba: Finca La Estacada (Tarancón, DO Uclés) es la primera ficha completa. Después, las bodegas de Arganda del Rey (DO Vinos de Madrid).

## 6. Requisitos funcionales

| ID | Requisito | Versión |
|---|---|---|
| RF-01 | Mapa de España con todas las zonas, con nombre visible y filtro por tipo de vino. Hecho a nivel de comunidad autónoma; pendiente el contorno de cada zona | v1 |
| RF-02 | Índice alfabético y por comunidad de todas las zonas, accesible sin mapa | v1 |
| RF-03 | Ficha de zona: figura de calidad, comunidad, provincias, subzonas, uvas con rol, tipos de vino, bodegas, fuente | v1 |
| RF-04 | Ficha de variedad: color, sinónimos, zonas donde es principal y donde está autorizada | v1 |
| RF-05 | Ficha de bodega: zona, municipio, coordenadas, web, vinos, nivel de detalle, fuente | v1 |
| RF-06 | Buscador en cliente por bodega, uva, zona y municipio, con sinónimos | v1 |
| RF-07 | Filtros combinables: tipo, crianza, uva, comunidad, figura de calidad | v1 |
| RF-08 | Ficha de vino: tipo, crianza, variedades con porcentaje, figura de calidad, premios | v2 |
| RF-09 | Página "Cómo leemos la calidad" con la escala oficial y las menciones de crianza | v1 |
| RF-10 | Botón "Corregir esta ficha" que abre un issue de GitHub con plantilla | v1 |
| RF-11 | Descarga del conjunto de datos (JSON y CSV) con su licencia | v1 |
| RF-12 | Bodegas cerca de mí, con permiso de ubicación | v3 |
| RF-14 | "Dónde comprar" en cada vino: tienda, enlace y añada, sin precio. Hecho para Uclés | v1 |
| RF-15 | Experiencias por bodega con fuente, y filtro por experiencia en el índice de bodegas. Hecho para Uclés | v1 |
| RF-13 | Puntuaciones de Parker y Peñín por vino y añada, con enlace a la fuente, y filtro por puntuación mínima | v2 |

## 7. Calidad del vino

La calidad se expresa con cuatro ejes, siempre separados en pantalla:

1. **Figura de calidad** de la zona: Vino de Pago (VP), DOCa/DOQ, DO, Vino de Calidad (VC), Vino de la Tierra (VT/IGP), o sin indicación geográfica.
2. **Mención de crianza** del vino: joven, roble, crianza, reserva, gran reserva, y las propias de generosos y espumosos.
3. **Puntuaciones de guías**: Robert Parker (The Wine Advocate) y Guía Peñín, ambas sobre 100 puntos.
4. **Premios públicos** con concurso, año y medalla.

### 7.1 Reglas para las puntuaciones

- Cada puntuación va ligada a un vino y a una añada concreta. Una nota sin añada no se publica.
- Solo se carga una puntuación si existe una fuente pública que la cite: la web de la bodega, una ficha abierta de la guía o una nota de prensa. Se guarda la URL y la fecha.
- Se registra el origen (`bodega`, `guia`, `prensa`) y la web lo muestra, porque una nota citada por la propia bodega no es lo mismo que una leída en la guía.
- No se descargan ni copian en bloque las bases de datos de las guías, que son de pago y están protegidas. No se reproducen notas de cata.
- Cada puntuación enlaza a la guía para quien quiera el detalle.
- Un vino sin puntuación no se muestra como peor: aparece como "sin puntuación publicada".

## 7 bis. Compra, afiliación y experiencias

### Compra y afiliación

- Los datos guardan el enlace limpio al producto: tienda, URL, añada si la página es de una añada concreta, y fecha de consulta. Nunca el código de afiliado.
- La afiliación se configura por tienda en `data/tiendas.json` (`afiliacion.activa`, `parametro`, `valor`). El código se añade al generar la página (`enlaceCompra` en `src/lib/datos.js`). Activar una tienda es cambiar una línea.
- Estado: ninguna tienda tiene afiliación activa. La web lo dice junto a los enlaces.
- Con afiliación activa, cada enlace lleva la etiqueta "afiliado", `rel="sponsored nofollow"` y un aviso visible. Pendiente de confirmar con asesoría los requisitos legales de ese aviso y de la publicidad de bebidas alcohólicas.
- Independencia: ni el orden de los vinos ni las puntuaciones dependen de la tienda ni de la comisión. Un vino sin enlace de compra se muestra igual que uno con enlace.
- No se publican precios ni disponibilidad: los da la tienda.
- El pie indica que el contenido se dirige a mayores de 18 años.

### Experiencias

- Tipos: `visita`, `cata`, `restaurante`, `alojamiento`, `tienda`, `eventos`, `otra`.
- Cada experiencia lleva al menos una fuente. Se indica que existe, no sus horarios ni precios, que cambian y los da la bodega.
- Una bodega sin experiencias cargadas no se presenta como "sin visitas": se dice que no hay datos.
- Fuentes previstas: web de la bodega, Rutas del Vino, guías de enoturismo y OpenStreetMap.

## 8. Fuentes de datos

| Fuente | Qué aporta | Licencia / uso | Prioridad |
|---|---|---|---|
| MAPA: registro y pliegos de DOP e IGP | Zonas, subzonas, municipios, variedades autorizadas | Reutilización de información pública | 1 |
| MAPA: cartografía de DOP e IGP | Geometría de cada zona | Reutilización de información pública | 1 |
| Consejos Reguladores | Listado de bodegas inscritas | Revisar aviso legal de cada uno | 2 |
| OpenStreetMap (`craft=winery`) | Coordenadas, bodegas sin DO | ODbL: atribución y misma licencia para la base derivada | 2 |
| Wikidata | Identificadores, webs, año de fundación | CC0 | 3 |
| Web de cada bodega | Vinos, tipo, crianza, variedades | Solo datos factuales, sin copiar textos ni fotos | 3 |
| Alta manual y pull requests | Correcciones y bodegas pequeñas | Aportación bajo la licencia del proyecto | 4 |
| Robert Parker (The Wine Advocate) y Guía Peñín | Puntuaciones por vino y añada | Solo notas citadas en fuentes públicas, una a una y con enlace | 3 |

Privacidad: de los listados de bodegas se cargan nombre comercial, razón social de sociedades, web y marcas. No se cargan teléfonos, correos electrónicos ni personas de contacto, aunque el listado los publique. Un titular que figura solo como persona física en un registro no se carga. Si el Consejo lo presenta como bodega con ese nombre en su web, se carga el nombre pero no la dirección ni las coordenadas, porque pueden ser un domicilio. La dirección postal y las coordenadas solo se publican cuando el titular es una sociedad o una cooperativa, o cuando la bodega anuncia visitas en el directorio de su Consejo Regulador.

### Criterios de carga de vinos y límites conocidos

Reglas que se aplican al cargar vinos desde la web de una bodega o de un Consejo Regulador. Cada una nace de un caso real.

| Regla | Caso que la motivó | Cómo queda en los datos |
|---|---|---|
| La mención de crianza no se deduce de la elaboración | Emilio Moro, Marqués de Riscal, José Pariente, Freixenet: la web describe barricas y lías, pero no dice si la etiqueta lleva «crianza» o «reserva» | `crianza: "sin-dato"`. Los meses de barrica solo van en `barrica_meses` si la bodega da la cifra |
| «Genérico» o tipo certificado no es «joven» | Rioja («Genérico») y Ribeiro (tipos certificados) | `crianza: "sin-mencion"` |
| Los porcentajes de uva son de una añada | Pago de Carraovejas publica una ficha por añada (2023 y 2021) y el corte cambia cada año | El porcentaje se carga y la fuente dice de qué añada es. El modelo no guarda la añada a nivel de vino |
| La denominación no se asigna por la bodega sin avisar | Martín Códax: su página de vinos no indica la denominación de cada uno | Se asigna la zona de la bodega, con `verificado: false` y la advertencia en la fuente |
| Si la fuente se contradice, el dato no se carga | Freixenet Brut Nature y Brut Rosé: la ficha da uvas incoherentes | `variedades: []` y la fuente lo explica |
| Un vino sin denominación declarada no se carga | Rosado y dulce de José Pariente | No aparecen. Podrán entrar como `figura: "sin-ig"` o Vino de la Tierra cuando haya fuente |
| Un tipo certificado no es una marca | Ribeiro: el Consejo certifica categorías por bodega | El nombre del vino es la categoría y la fuente lo advierte |
| Nombre de persona: se excluye el nombre con dos apellidos; «Nombre Apellido» se trata como nombre comercial | Penedès y Cariñena: muchos nombres de bodega son el de su fundador | No se cargan 7 entradas de Penedès ni 1 de Cariñena. Las demás van sin dirección |
| Un directorio que solo se pinta con JavaScript se lee con navegador | Cariñena y Penedès | El texto leído se guarda tal cual y la fuente indica «leído con navegador» |
| El listado de Jerez es común a Jerez y a Manzanilla-Sanlúcar y no dice en cuál elabora cada bodega | Jerez (sherry.wine) | Se asigna solo Jerez; Manzanilla queda sin bodegas hasta tener una fuente que las distinga |
| Valtiendas se lee con navegador | dopvaltiendas.com no responde a la descarga directa | 9 bodegas con municipio; el texto leído se guarda como fuente |
| Los CSV de Galicia solo añaden lo que falta | Rías Baixas, Ribeiro, Valdeorras, Monterrei y Barbanza e Iria | `candidatos_galicia.py`: entra el nombre que figura en la fuente oficial descargada; sin dirección |
| Málaga y Sierras de Málaga no se leen | El robots.txt de vinomalaga.com excluye a todo agente salvo Googlebot | Quedan sin bodegas hasta tener otra fuente oficial |
| Terra Alta se carga desde el catálogo de vinos del Consejo | Su web no publica directorio | Solo las bodegas del catálogo, sin municipio; Cellers Unió y Estones, ya en Montsant, suman la zona |
| En Utiel-Requena, la persona física con nombre comercial entra por el nombre comercial | Los listados dan «NOMBRE Y APELLIDOS (BODEGA X)» | Se carga «Bodega X» sin razón social ni dirección |
| La provincia deja de ser obligatoria | El directorio de la DO Catalunya (cuatro provincias) no dice dónde está cada bodega | 64 fichas sin provincia; el esquema v5 solo exige id, nombre, comunidad y nivel de detalle |
| Una bodega inscrita en varias zonas tiene una sola ficha | Castell d'Or, Freixenet, Albet i Noya… | `listas.py` añade la zona a la ficha existente si coinciden el nombre y la comunidad autónoma; nunca entre comunidades |
| Si un Consejo ya se carga entero de su directorio, su CSV de candidatos solo se revisa | Empordà, Penedès, Priorat, Montsant | Evita duplicados por variantes del nombre |
| Málaga, Sierras de Málaga y Condado de Huelva se cargan del organismo de control | Las webs de sus Consejos no se pueden leer (robots.txt o sin respuesta) | Fuente: listados de operadores de la FCCAA; solo nombre y razón social, sin municipio |
| Imágenes de zona opcionales | `public/img/zonas/<id>.webp` | Si el fichero existe, la ficha de la zona lo muestra con el pie «Ilustración generada; no es una fotografía del lugar» |
| Un listado de candidatos ajeno solo entra si se contrasta con la fuente oficial | CSV de León, Tierra del Vino de Zamora, Cebreros y Cigales, transcritos por otra herramienta | `scripts/ingesta/candidatos_csv.py` descarga la fuente y descarta el nombre o el municipio que no aparezca en ella |
| Estar en el directorio de un Consejo no equivale a tener certificado vigente | Bierzo: 6 de las 59 bodegas del directorio no figuran en el listado de operadores certificados de 05/11/2026 | Esas 6 van con `verificado: false`; las otras 53 citan el listado como segunda fuente |

Acceso a las fuentes: antes de leer un sitio se comprueba su `robots.txt`. A 8 de diciembre de 2026, los 17 sitios usados para bodegas y vinos lo permiten (el del Consejo del Bierzo no publica `robots.txt`). Las webs que rechazan el acceso automático no se fuerzan: Toro, Protos, Pazo de Señoráns y Codorníu quedan sin leer.

Reglas: cada registro guarda `fuentes[]` con URL y fecha; un dato sin fuente se marca `verificado: false` y la web lo señala.

**Licencia (decidido en v2):** el conjunto de datos se publica bajo ODbL 1.0 y el código bajo MIT. Consecuencias:

- Atribución visible en la web y en el repositorio: "Contiene datos de © colaboradores de OpenStreetMap", además del resto de fuentes.
- Quien reutilice la base debe citarla y publicar sus mejoras bajo la misma licencia.
- Fichero `LICENSE-DATA` (ODbL) separado de `LICENSE` (MIT) en la raíz.
- Sin coste: ni la licencia ni GitHub Pages para repositorio público lo tienen.

## 9. Modelo de datos

Esquema formal en `schema/bodegas.schema.v5.json`. Los datos viven en `data/` y se validan con `npm run validar`.

### 9.1 Entidades

```
zona 1───n zona            (subzonas, por zona_padre)
zona n───n variedad        (zona_variedad: rol, color)
zona 1───n bodega
bodega 1──n vino
vino n───n variedad        (vino_variedad: porcentaje)
vino 1───n premio
vino 1───n puntuacion      (guía, puntos, añada, fuente)
* ───n fuente              (todo registro lleva fuentes)
```

### 9.2 Campos

**zona**

| Campo | Tipo | Notas |
|---|---|---|
| `id` | slug | `vinos-de-madrid`, `vinos-de-madrid--arganda` |
| `nombre` | texto | Nombre oficial |
| `figura` | enum | `VP`, `DOCa`, `DO`, `VC`, `VT`, `subzona` |
| `sello_ue` | enum | `DOP`, `IGP` |
| `zona_padre` | slug o null | Solo en subzonas |
| `ccaa` | lista | Una o varias comunidades |
| `provincias` | lista | |
| `centro` | `[lon, lat]` | Punto para el mapa |
| `geometria` | ruta | `geo/<id>.geojson` |
| `tipos_vino` | lista enum | `tinto`, `blanco`, `rosado`, `espumoso`, `generoso`, `dulce` |
| `variedades` | lista | `{variedad, rol, color}` |
| `consejo_regulador` | objeto | `{nombre, municipio, web}` |
| `expediente_ue` | texto | Ej. `PDO-ES-A0117` |
| `cifras` | objeto | `{campana, hectareas, viticultores, bodegas_no_embotelladoras, bodegas_embotelladoras, bodegas_inscritas}` |
| `verificado` | booleano | |
| `fuentes` | lista | `{url, fecha, que}` |

**variedad**

| Campo | Tipo | Notas |
|---|---|---|
| `id` | slug | `tempranillo` |
| `nombre` | texto | Nombre principal |
| `color` | enum | `tinta`, `blanca` |
| `sinonimos` | lista | `{nombre, ambito}`: Tinto Fino, Cencibel, Tinta de Toro |
| `origen` | texto | Opcional |

**bodega**

| Campo | Tipo | Notas |
|---|---|---|
| `id` | slug | `<municipio>-<nombre>` |
| `nombre` | texto | Nombre comercial |
| `razon_social` | texto | Opcional |
| `zonas` | lista de slug | Una bodega puede estar en varias, o en ninguna |
| `direccion` | texto | Opcional |
| `municipio` | texto | Opcional: solo si la fuente lo da sin ambigüedad |
| `provincia`, `ccaa` | texto | |
| `coordenadas` | `[lon, lat]` | |
| `coordenadas_precision` | `direccion` o `municipio` | Solo si las coordenadas son una geocodificación (Nominatim, OpenStreetMap) y no vienen de la bodega o de su Consejo |
| `registro_ue`, `pliego_url`, `distingue_principales` (zona) | fecha, URL, booleano | Del MAPA; `consejo_regulador` admite además `direccion`, `cp` y `provincia` |
| `web` | URL | |
| `fundacion` | año | Opcional |
| `visitas` | booleano o null | Enoturismo |
| `detalle` | enum | `basico`, `medio`, `completo` |
| `ids_externos` | objeto | `{osm, wikidata}` |
| `experiencias` | lista | `{tipo, detalle, reserva_url, fuentes}` |
| `marcas` | lista de texto | Marcas comerciales declaradas al Consejo Regulador |
| `verificado`, `fuentes` | | Igual que en zona |

**tienda**

| Campo | Tipo | Notas |
|---|---|---|
| `id` | slug | `el-corte-ingles` |
| `nombre`, `web` | texto, URL | |
| `tipo` | enum | `bodega`, `tienda`, `gran-superficie` |
| `afiliacion` | objeto | `{activa, red, parametro, valor}`; `parametro` y `valor` obligatorios si está activa |

**puntuacion** (dentro de vino)

| Campo | Tipo | Notas |
|---|---|---|
| `guia` | enum | `parker`, `penin` |
| `puntos` | entero | 50 a 100 |
| `anada` | año | Obligatorio |
| `origen` | enum | `bodega`, `guia`, `prensa` |
| `url` | URL | Página pública donde figura la nota |
| `fecha` | fecha | Día de la consulta |

**vino**

| Campo | Tipo | Notas |
|---|---|---|
| `id` | slug | `<bodega>--<nombre>` |
| `bodega` | slug | |
| `nombre` | texto | |
| `zona` | slug o null | Zona o subzona de la etiqueta; null si no tiene |
| `figura` | enum | `VP`, `DOCa`, `DO`, `VC`, `VT`, `sin-ig` |
| `tipo` | enum | Igual que `tipos_vino` |
| `crianza` | enum | `joven`, `roble`, `crianza`, `reserva`, `gran-reserva`, `otra`, `sin-dato`. Solo la mención que declara la bodega; no se deduce de los meses |
| `barrica_meses` | entero | Meses en barrica, si la bodega los publica |
| `variedades` | lista | `{variedad, porcentaje}` |
| `ecologico` | booleano o null | |
| `premios` | lista | `{concurso, anio, anada, medalla, url}` |
| `compra` | lista | `{tienda, url, anada, fecha}` |
| `puntuaciones` | lista | `{guia, puntos, anada, origen, url, fecha}` |
| `verificado`, `fuentes` | | |

### 9.3 Ficheros

```
data/
  tiendas.json               # tiendas y su configuración de afiliación
  zonas.json                 # todas las zonas y subzonas
  variedades.json            # todas las variedades con sinónimos
  bodegas/<ccaa>.json        # una lista por comunidad
  vinos/<zona>.json          # una lista por zona
  geo/<zona>.geojson         # geometría simplificada
schema/
  bodegas.schema.v5.json
```

## 10. Arquitectura

- **Generador:** Astro, salida 100 % estática.
- **Mapa:** SVG generado en el build con las comunidades autónomas (geometría del IGN vía es-atlas), sin dependencias en el navegador. Cuando esté la cartografía de zonas del MAPA en `data/geo/`, se valora MapLibre GL para el contorno de cada zona. Esa cartografía se descarga a mano porque exige resolver un captcha.
- **Búsqueda:** índice propio en `/buscar.json` y un script en la portada, con sinónimos y sin distinguir acentos. Pagefind queda como alternativa cuando el índice crezca a miles de bodegas.
- **Datos:** JSON en el repositorio, validados contra el esquema en CI.
- **Despliegue:** GitHub Actions a GitHub Pages en cada push a `main`.
- **Actualización:** scripts de ingesta en `scripts/ingesta/` que se ejecutan a mano y fusionan sin pisar lo curado. Pendiente: flujo programado mensual que abra un pull request para revisión humana. Nada se publica sin revisión.

```
bodegas-espana/
  data/            schema/           scripts/ingesta/   scripts/generar-mapa.mjs
  src/pages/       index.astro  zonas/[id].astro  variedades/[id].astro  bodegas/[id].astro
  src/components/  MapaSituacion.astro  FiltroTipo.astro
  src/lib/         datos.js  mapa.js  mapa.generado.json
  .github/workflows/  deploy.yml  validar-datos.yml
```

Límite a vigilar: GitHub Pages admite sitios de hasta 1 GB. Con unas 4.000 fichas de bodega y sin fotos alojadas, el sitio queda muy por debajo.

## 11. Diseño

- Dirección del prototipo: fondo oscuro color vino, tipografía condensada de cartel y color de punto por tipo de vino.
- Corrección tras la revisión: la portada lista todas las zonas con filtros por comunidad y figura, para que ninguna dependa de tocar el mapa.
- Fichas de zona y bodega aprobadas en el lienzo y trasladadas al repositorio.
- Accesibilidad: WCAG 2.1 AA, todo usable con teclado, y el color nunca es la única señal.
- Rendimiento: LCP por debajo de 2,5 s en móvil, y el mapa se carga en diferido.

## 12. SEO y visibilidad

- URL limpias por zona, variedad y bodega.
- Datos estructurados `Winery` y `Place` en cada ficha.
- `sitemap.xml` y `llms.txt` generados en el build (pendiente).

## 13. Métricas de éxito

| Métrica | Objetivo v1 |
|---|---|
| Zonas oficiales cargadas | 100 % |
| Zonas con todas sus variedades autorizadas | 100 % |
| Bodegas de Consejos Reguladores con ficha | 90 % o más |
| Fichas de bodega en nivel `medio` o `completo` | 30 % o más |
| Registros con fuente | 100 % |
| Puntuaciones con URL pública y añada | 100 % |

## 14. Riesgos

| Riesgo | Mitigación |
|---|---|
| Listados de bodegas dispersos y en formatos distintos | Ingesta por zona, priorizando por número de bodegas |
| Datos de vinos escasos | v1 sin catálogo completo; v2 por zonas |
| Condiciones de uso de algunos Consejos | Usar solo datos factuales y enlazar la fuente |
| Datos que caducan | Flujo mensual con diff y fecha visible en cada ficha |
| Sesgo hacia zonas famosas | Requisitos RC-01 a RC-04 como puerta de publicación |
| Reclamación de una guía por el uso de sus notas | Solo notas ya públicas, una a una, con enlace y sin notas de cata; retirada inmediata si lo piden |
| La afiliación resta credibilidad | Aviso visible, enlaces marcados y reglas de independencia del apartado 7 bis |
| Enlaces de compra rotos o de añadas agotadas | Fecha de consulta en cada enlace y revisión en el flujo de actualización |
| Cobertura desigual de puntuaciones | Mostrar "sin puntuación publicada" y no ordenar por nota por defecto |

## 15. Plan por versiones

| Versión | Contenido | Criterio de salida |
|---|---|---|
| v1 | Zonas, subzonas, variedades, mapa, índice, bodegas en nivel básico | RC-01 a RC-07 cumplidos. Hoy: RC-01, RC-03, RC-04, RC-06 y RC-10 hechos; RC-02 y RC-05 parciales; RC-07 al 76 % (3.391 de 4.362) |
| v2 | Catálogo de vinos por zona, premios, puntuaciones de Parker y Peñín, fichas completas | 30 % de bodegas con vinos |
| v3 | Bodegas cerca de mí, rutas, versión en inglés | Por definir |

## 16. Decisiones y preguntas abiertas

**Cerradas en v2**

1. Primera ficha de prueba: Finca La Estacada (Tarancón).
2. Licencia de datos: ODbL 1.0.
3. Entran todas las bodegas, con o sin DO o IGP.
4. Puntuaciones: Parker y Peñín, con las reglas del apartado 7.1.

**Abiertas**

1. Nombre y dominio del proyecto.
2. Programa o programas de afiliación (tiendas, red y condiciones).
3. Orden de carga de bodegas: por número de bodegas inscritas, por cercanía (Vinos de Madrid) o por notoriedad.
4. ¿Se añaden más guías o concursos en v2 (Decanter, Bacchus, Concours Mondial de Bruxelles)?

## 17. Fuentes consultadas para este PRD

- MAPA, informe de DOP de vinos, campaña 2022/2023: https://www.mapa.gob.es/en/alimentacion/temas/calidad-diferenciada/informedops2022-2023_tcm38-690955.doc
- MAPA, nota de prensa campaña 2016/2017 (número de bodegas): https://www.mapa.gob.es/dam/mapa/contenido/prensa/notas-de-prensa/documentos/documentos-2018/180619publicaciondatosvinocalidaddiferenciada.pdf
- MAPA, cartografía de DOP e IGP de vinos: https://www.mapa.gob.es/en/cartografia-y-sig/ide/descargas/alimentacion/vinos
- Vinetur, recuento de DOP e IGP (2022): https://www.vinetur.com/2022112471367/cuantas-igps-y-dops-hay-en-espana.html
- Comunidad de Madrid, DOP Vinos de Madrid: https://www.comunidad.madrid/node/74052
- Foods and Wines from Spain, DO Uclés: https://www.foodswinesfromspain.com/en/wine/regions/the-meseta/ucles-do
- BOE, variedades de la DO Uclés: https://boe.es/boe/dias/2009/05/20/pdfs/BOE-A-2009-8385.pdf
- Turismo de Extremadura, subzonas de Ribera del Guadiana: https://admin.turismoextremadura.juntaex.es/en/ven-a-extremadura/Denominaciones-de-origen-00001
- MAPA, pliego de la IGP Bailén: https://www.mapa.gob.es/images/es/bailen_2014_06_27_tcm30-209936.pdf
- Turismo de Galicia, denominaciones de origen: https://www.turismo.gal/presentacion-paseando-entre-vinedos?langId=es_ES
- Museo do Viño de Galicia, uvas y vinos: https://museovinogalicia.xunta.gal/en/the-wine/grapes-and-wines-of-galicia
- Alimarket, ficha de Bodegas Finca La Estacada: https://www.alimarket.es/alimentacion/empresa/432198/bodegas-finca-la-estacada--s-l-
- Turismo de Castilla-La Mancha, Finca La Estacada: https://en.www.turismocastillalamancha.es/de-vinos/bodegas-finca-la-estacada-7559
- Guía Peñín, ficha de Finca La Estacada: https://guiapenin.wine/en-finca-la-estacada
- MAPA, listado de DOP e IGP por comunidad (2 de julio de 2026): https://www.mapa.gob.es/es/dam/jcr:fdf0c8b7-f92c-404b-ba48-0868c79cb514/04_igs_por_ccaa.pdf
- MAPA, variedades autorizadas en las indicaciones geográficas (9 de julio de 2026): https://www.mapa.gob.es/es/dam/jcr:0249fe88-d47a-45eb-b3ac-9e902068ce39/top_vitis.pdf
- MAPA, datos de las DOP de vinos, campaña 2023/2024: https://www.mapa.gob.es/es/dam/jcr:2a49b727-24c9-4d11-aec6-3a6f44dc3b9e/Informe%20DOPs%202023_2024.pdf
- Consejo Regulador de la DO Vinos de Madrid, memoria 2023 (listado de bodegas): https://vinosdemadrid.es/wp-content/uploads/2024/11/memoria-2023-min-41-80.pdf
