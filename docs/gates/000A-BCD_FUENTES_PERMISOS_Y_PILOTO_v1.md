# 000A-BCD — Fuentes, permisos y selección del piloto · v1

Fecha: 2026-12-10 | Gate: 000A, apartados B, C y D (parcial) | Estado del gate: **NO_GO_PENDING_EVIDENCE** (sin cambio)

Auditoría de solo lectura. No se ha extraído catálogo ni precio alguno, no se ha creado ninguna cuenta y no se ha gastado nada. Ningún conector queda autorizado.

## 1. Método

Por cada uno de los 65 dominios del registro 001 se hicieron, como máximo, cuatro peticiones con un agente identificado: portada, `robots.txt` y hasta dos páginas legales enlazadas desde la portada. Los scripts están en `docs/gates/herramientas/`. Cuando un sitio respondió 403 o 405 no se insistió ni se cambió de agente.

Las redes de afiliación y las API se comprobaron en documentación pública localizada con búsqueda web.

Límites de esta pasada:

- Un 403 puede deberse a la IP del entorno de auditoría y no a una política del sitio. Se registra como bloqueo, no como prohibición contractual.
- Las cláusulas se localizaron por palabras clave en la página legal enlazada desde la portada. Condiciones situadas en otra página no se han leído.
- La interpretación de las cláusulas es propia y no sustituye a la asesoría jurídica que pide el gate.
- No se ha comprobado catálogo, GTIN, añada, formatos, envío ni disponibilidad: exigiría leer fichas de producto, que es lo que el gate aún no autoriza.

## 2. Resultado por estado

| Estado | Fuentes |
|---|---|
| Dominio verificado (responde 200) | 44 |
| Bloquea al agente (403/405) | 16 |
| Condiciones que prohíben la extracción | 2 |
| Sin respuesta | 3 |

- **Bloquean al agente:** Bodeboca, Decántalo, Lavinia, Wine is Social, Vinatis, Santa Cecilia, Mundovino, El Corte Inglés, Carrefour, Hipercor, Eroski, Wine-Searcher, Vivino, Protos, Wine Spectator, CellarTracker.
- **Prohibición expresa de extracción:** Bigcrafters, Amazon España.
- **Uso comercial excluido o limitado a fines personales en el aviso legal:** Vila Viniteca, Aldi, Consum, Muga, CVNE, Numanthia, Abadía Retuerta.
- **Vetan por nombre a rastreadores de IA en robots.txt:** Vinissimus, Lavinia, Coalla, Mundovino, Amazon España, Wine Spectator.
- **Sin respuesta:** Oferoo, Teso La Monja, Codorníu.
- **Ningún `robots.txt` leído veta todo el sitio a todos los agentes.** Eso no equivale a licencia.

## 3. Fuentes P0

| Fuente | Estado | Acceso automatizado | Vía autorizada detectada |
|---|---|---|---|
| Bodeboca | BLOCKED_TO_AUTOMATED_AGENT | NO | AFFILIATE_FEED_LEAD |
| Decántalo | BLOCKED_TO_AUTOMATED_AGENT | NO | AFFILIATE_LEAD |
| Vinissimus | DOMAIN_VERIFIED | UNKNOWN | ninguna |
| Vila Viniteca | DOMAIN_VERIFIED | UNKNOWN | ninguna |
| Amazon España | TERMS_PROHIBIT_EXTRACTION | NO | OFFICIAL_API_REQUIRES_ASSOCIATES |
| Keepa | DOMAIN_VERIFIED | UNKNOWN | OFFICIAL_API_PAID |

## 4. Vías autorizadas encontradas

| Vía | Qué se ha comprobado | Qué falta |
|---|---|---|
| Vinatis ES en Tradedoubler | El directorio público declara feed de productos, deep linking y comparadores de precios como tipo de editor admitido | Alta como editor y aceptación en el programa; leer el acuerdo de editor |
| Bodeboca en Daisycon y TradeTracker | Daisycon declara feed posible y anuncios de listado de producto no permitidos; TradeTracker publica un caso de éxito | Alta; confirmar si el feed puede mostrarse en un comparador |
| Decántalo en Daisycon | Existe campaña internacional | Confirmar feed y condiciones |
| Amazon Creators API | Sustituye a PA-API 5 y se rige por la licencia del Programa de Afiliados | Cuenta de Afiliados; leer la licencia sobre caché, histórico y comparación |
| Keepa API | API de pago, solo Amazon | Tarifa oficial; supera el presupuesto de 0 EUR |
| Wine-Searcher API | API comercial para profesionales | Tarifa y condiciones; el sitio rechaza al agente |

Daisycon no figura en el registro 001 y aloja dos de las tiendas P0: conviene añadirla como candidata.

## 5. Matriz de permisos (apartado C)

La matriz completa por fuente está en `001_NATIONAL_WINE_COMMERCIAL_SOURCE_REGISTRY_v2.csv`. Resumen:

| Permiso | YES | NO | UNKNOWN |
|---|---|---|---|
| Acceso automatizado | 0 | 18 | 47 |
| Comparación con terceros | 0 | 9 | 56 |
| Histórico | 0 | 2 | 63 |
| Exportación | 0 | 9 | 56 |

No hay ningún YES. Caché, publicación de precios, imágenes, atribución, ámbito territorial y revocación siguen en UNKNOWN para las 65 fuentes: solo constan en acuerdos de afiliación o de API que no se pueden leer sin alta.

## 6. Piloto (apartado D)

Por decisión del titular (2026-12-10) el piloto pasa a las denominaciones con catálogo en el inventario: **Rioja, Penedès, Navarra, Terra Alta y Ribeiro**. Toro, Ribera del Duero, Ribeira Sacra y Rías Baixas se incorporarán cuando tengan catálogo.

`000A-D_SELECCION_PILOTO_v1.csv` contiene 100 referencias, 20 por denominación:

- Una por bodega, para no sesgar hacia las bodegas con más vinos.
- Prioridad a bodegas con web propia registrada; orden y elección deterministas por hash del identificador, reproducibles.
- Añada y formato en UNKNOWN y disponibilidad no asumida, porque el inventario no los recoge.

Falta la muestra de IGP y la comparación con hasta tres fuentes autorizadas: hoy no existe ninguna.

## 7. Dictamen

El gate sigue en **NO_GO_PENDING_EVIDENCE**. La condición «al menos tres fuentes con permisos compatibles con el piloto» no se cumple: hay cero.

Acciones que lo desbloquearían, todas pendientes de autorización del titular porque implican altas:

1. Alta como editor en Tradedoubler, Daisycon y TradeTracker (el coste del alta no se ha verificado) y solicitud a los programas de Vinatis, Bodeboca y Decántalo.
2. Lectura de los acuerdos de editor para rellenar caché, histórico, publicación y comparación.
3. Solicitud de acuerdo directo a las tiendas P0 sin programa localizado (Vinissimus, Vila Viniteca).
4. Revisión jurídica de las cláusulas de uso no comercial antes de tratar cualquier tienda de bodega como fuente.

Mientras tanto, el piloto solo puede ejecutarse con fixtures sintéticos declarados como tales.
