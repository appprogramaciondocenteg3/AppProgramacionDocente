# SPEC — interfaz-exportar: exportar desde la pantalla del horario

## Encargo
- Funcionalidad y responsable: «Cambios aplicados» y «Exportar» en la franja de cifras. Hecho con Claude Code.
- Sesión: **16g · Exportar** (`docs/sesiones/16g.md`). Tipo: interfaz (`frontend/`). `backend/`, `legacy/` y `tools/` no se tocan.
- Tarjeta de GitHub Projects: no aplica.
- Usuario, situación concreta y decisión: la coordinación terminó de editar y tiene que llevar los cambios a la planilla o compartir el horario. Elige qué tablas bajar y en qué formato.
- Estado: acordada en lo de A18 (decisión del equipo); lo marcado [PROP] lo revisa el equipo.
- Fecha y resultado de la revisión: 2026-12-22, en otro chat. Cinco hallazgos corregidos con su prueba y uno pedido a la API; se puede fusionar. Ver «Revisión».

## Comportamiento actual y cambio solicitado

**App antigua** [OBS]: «Guardar» (`PF_App.html › guardar`) escribía los pendientes en la planilla. La tabla de paralelos y horarios (`mostrarTabla`) salía en el detalle, con casillas de qué incluye y qué campos, y se copiaba o se escribía en una hoja. La semana se copiaba al portapapeles (`copiarSemana`).

**Mockup V4:** la franja termina con «N cambios sin guardar», «Deshacer» y «Guardar».

**Ahora** [CONF equipo, A18]: no hay «Guardar», porque cada cambio ya quedó en el servidor.

| En el V4 | En la app |
|---|---|
| «N cambios sin guardar» / «Sin cambios» | «N cambios aplicados» / «Sin cambios» |
| «Guardar», bloqueado sin cambios | «Exportar», disponible también sin cambios: el horario completo se exporta igual |

**Fuera de esta entrega:** ver la tabla en pantalla y copiarla, o copiar la semana, al portapapeles; las casillas «Incluye» de `mostrarTabla` (se logra lo mismo desmarcando en la lista); un historial permanente de cambios (MOCKUP 2); escribir en la planilla de Google.

## Datos e interfaces

Las dos rutas son de la 13c2 (specs/escenario-exportar, «Datos e interfaces»). Exportar no cambia la versión: el escenario no se recarga.

| En la pantalla | De dónde sale |
|---|---|
| «N cambios aplicados» | `edicion.porDeshacer`, no el largo de `pendientes` (nota de la 13c) |
| Las tablas, su nombre, si se pueden bajar y por qué no | `GET …/exportar › tablas` |
| «Desde la importación cambiaron…» | `GET …/exportar › cambios` |
| «Descargar Excel» | `POST …/exportar`, `formato: "xlsx"`, con las tablas marcadas |
| «CSV» de una fila | `POST …/exportar`, `formato: "csv"`, `separador: ";"`, con esa tabla |
| El nombre del archivo y su versión | `Content-Disposition`; sin él, la respuesta no es el archivo y no se guarda |

Archivos (`frontend/src/app/horario/`):
- `components/exportar/`: el diálogo.
- `services/exportar.service.ts`: los dos pedidos y su estado; provisto en la página.
- `utils/exportar.ts`: la selección a partir de `Filtros` y la lectura del nombre del archivo (funciones puras).

**La selección** (`horarios` y `semana`), por ejemplo:

```json
{"asignaturas": ["AAA1001"], "profesores": ["EVA LUNA"], "salas": [4, "A3"], "campos": {"LAB": true}}
```

- `salas`: la columna desde 1; `Filtros.salas` la guarda desde 0. `profesores`: el nombre comparable, que la API vuelve a comparar igual.
- `campos`: solo las columnas que la persona tocó; el resto lo decide la API.
- `combinacion`: los paralelos, si la semana muestra una combinación. Solo la usa `semana`, y solo recorta lo marcado, como en la app antigua. Por eso `asignaturas` lleva también las de la combinación: con un enlace desde Diagnósticos pueden no estar marcadas, y sin ellas la semana exportada perdía clases sin avisar.

## Funciones antiguas que cubre

`guardar` (la reemplaza «Exportar», A18), `mostrarTabla` (sin la vista previa ni «Incluye»), `alternarCampoTabla`, `tablaAPlanilla` (ahora es un archivo). `mostrarTablaProfesores` y `mostrarTablaAsignaturas` solo llaman a `mostrarTabla`.

Siguen pendientes: `alternarFuenteTabla`, `htmlTabla`, `copiarTabla` y `copiarSemana` (pregunta 1).

## Reglas y decisiones abiertas

- Obligatoria [CONF equipo, A18]: exportar no vacía la lista ni cambia el horario, y el diálogo lo dice.
- Obligatoria [OBS, R-EXP-01]: la tabla de horarios junta lo marcado en las tres pestañas. Sin nada marcado no se puede bajar, y se dice qué hacer. El diálogo dice cuánto hay marcado: al abrir solo está marcado el primer semestre.
- Obligatoria [OBS]: con profesores marcados, la columna Profesor parte marcada, salvo que se haya tocado (la API hace lo mismo).
- Obligatoria: si el servidor tiene otra versión del horario, no se baja nada y se ofrece cargarlo de nuevo.
- «Exportar» se bloquea en los modos mover y asignar (como «Guardar» en el V4), mientras se aplica un cambio o se genera la predicción, y si hay que cargar de nuevo.
- [PROP 1] Parten marcadas todas las tablas que se pueden bajar.
- [PROP 2] El CSV va con `;`, el separador de Excel en español, y un archivo por tabla.
- [PROP 3] La lista del panel de diagnóstico se titula «Cambios aplicados», sin número: su largo puede no ser el de la franja (un paralelo nuevo son dos cambios y un paso de deshacer) y dos cifras distintas confunden.

**Preguntas:**
1. (Equipo) ¿Hace falta copiar la tabla o la semana al portapapeles, como en la app antigua, o basta con el archivo? No frena.

**Pedidos a la API:** ninguno que frene.
- Una disponibilidad aceptada al mover (`tipo: "disponibilidad"`) no sale en ninguna tabla, aunque cambia la celda «Disponibilidad» de la planilla. Hace falta en `celdas` o en una tabla propia, y en `cambios`. Mientras tanto, el diálogo lo avisa (revisión, H5).
- Las columnas marcadas por defecto están escritas en la pantalla, iguales a `CAMPOS_POR_DEFECTO` del motor; `GET …/exportar` podría entregarlas.

## Criterios de aceptación

- Dado un escenario con `porDeshacer` 1 y dos `pendientes`, cuando se abre, entonces la franja dice «1 cambio aplicado».
- Dado un escenario sin predicción, cuando se abre «Exportar», entonces «Estimación» sale bloqueada con el motivo de la API y las demás se pueden bajar.
- Dada una sala marcada en la lista, cuando se baja la tabla de horarios, entonces el pedido lleva su columna desde 1.
- Dada la lista sin nada marcado, entonces «Horarios» y «Semana» están bloqueadas y no van en el Excel.
- Dado un error de la API al bajar, entonces se ve su `mensaje`, aunque la respuesta llegue como archivo.
- Dado que otra persona cambió el horario, cuando se abre «Exportar», entonces no se ofrece ninguna descarga y sí «Cargar de nuevo».
- Dado el diálogo abierto, cuando se pulsa Ctrl + Z, entonces no se deshace nada.

## Verificación de punta a punta

Con el servidor real y `fixtures/importacion-a`: importar, generar la predicción, aplicar dos cambios, bajar el Excel y el CSV de cada tabla, y abrirlos. «Celdas cambiadas» trae las de los dos cambios, con su antes y después; la versión y «2 cambios aplicados» no cambian.

## Entrega

- **Pruebas:** `npm test -- --watch=false`, 492 en verde (antes, 478); `npm run build` sin avisos; Prettier. Nuevas: `exportar.spec.ts` en `pages/horario-page/` (11) y en `utils/` (3).
- **De punta a punta** (2026-12-22, Chromium, servidor real, `fixtures/importacion-a`, archivos fuera del repositorio): importar, predecir, mover AAA1001-01 a Lu 3-4 y pedir la A3 de FIN100-14-01. Se bajaron el Excel de diez hojas y los diez CSV, y se abrieron: cada CSV es igual a su hoja. «Celdas cambiadas» trae D3, I3, D4 e I4 (la réplica va con la clase) y «Marcas A3», Q3. La versión siguió en 4 y la franja en «2 cambios aplicados». También: sin predicción, en el modo mover, con una combinación y con otra versión en el servidor.
- **Capturas** a 1440×900, 1366×768 y 390 px, junto a las del V4: sin desborde horizontal.
- **Diferencias con el V4:** la franja usa dos filas (102 px), porque lleva además «Buscar clases que conviene mover» y «Parámetros de la predicción», que el V4 no tiene. En celular, Deshacer y Exportar van en la franja y no en una barra fija abajo: ahí la app abre las hojas del detalle y del diagnóstico.
- **Observado:** Chromium frena la undécima descarga si se piden once seguidas en pocos segundos; espaciadas bajan todas. Para bajar todo está el Excel.
- **Sin comprobar:** abrir los archivos en Excel o Google Sheets (se abrieron con openpyxl y `csv`), lector de pantalla, otros navegadores y una planilla grande.
- **Revisión independiente:** hecha el 2026-12-22, abajo.

## Revisión

Revisión independiente (2026-12-22, Claude Code), en otro chat, desde la rama de la sesión (`ab37b2a`). Miró el cambio, este SPEC, el contrato de specs/escenario-exportar, `PF_App.html` (`guardar`, `mostrarTabla`, `alternarCampoTabla`, `tablaAPlanilla`, `clasesVisibles`, `semanaComoTabla`, `tablaHorarios`, `verCombinacion`) y la franja del V4.

**Corregido, cada uno con una prueba que falla sin el arreglo:**
- **H1.** Una respuesta 200 que no es el archivo (la página de un proxy) se guardaba como `horario.xlsx` y decía «Se descargó»; sin nombre tampoco se comprobaba la versión. Ahora, sin el nombre que pone la API, es un error y no se guarda nada. Si la API pasa a otro origen (CORS), tiene que exponer `Content-Disposition`.
- **H2.** Si el horario cambiaba durante la descarga, el botón desaparecía con el foco puesto: quedaba fuera del diálogo, y Esc cerraba además el detalle de la clase que estaba detrás. El foco pasa al diálogo.
- **H3.** Con una combinación, «Horarios» decía traer «lo marcado en la lista y la combinación», pero trae todos los paralelos de esas asignaturas (R-EXP-01: van completas). El texto ahora lo dice; el archivo no cambia.
- **H4.** Al abrir el diálogo, Deshacer y «Exportar» se corrían 12 px, porque la etiqueta `app-exportar` ocupaba un lugar en la franja.
- **H5.** Una disponibilidad aceptada cuenta como cambio aplicado y no va en ningún archivo, sin aviso. El diálogo lo dice; el arreglo de fondo es de la API («Pedidos a la API»). La descripción de los profesores dice que incluye lo corregido.

**Pruebas:** 503 en verde (antes, 492). Se dañó el código a propósito de 18 formas y se corrió `exportar.spec.ts`: ya no sobrevive ninguna de las que siguen en el código. Faltaban pruebas de cerrar durante la descarga, sin conexión, profesores, salas y A3 desde la pantalla, «Reintentar» y «Exportar» bloqueado al mover, al generar la predicción y con otra versión.

**Comprobado con el servidor real y `fixtures/importacion-a`:**
- Lo marcado (asignatura, profesor, sala, combinación) sale en «Horarios» y «Semana» igual que en la pantalla; un profesor corregido sale con su nombre nuevo. Mover, cambiar el tipo y pedir la A3 salen en sus tablas.
- Los diez CSV son iguales a las hojas del Excel; la versión y la cuenta de cambios no cambian al exportar.
- Sin predicción, fotografía vencida (se alteró su huella en un escenario de prueba), otra versión en el servidor, sin conexión, error 502 y cerrar durante la descarga. En el modo mover no se abre. El modo asignar se comprobó solo en el código: usa la misma condición, `enModo()`.
- Tab recorre el diálogo y Esc devuelve el foco a «Exportar». A 1440×900, 1366×768 y 390 px todo cabe, sin desborde.
- Franja, contra `main` con predicción: a 1440, 1366 y 1280 px baja de 117 a 101 px; a 390 queda igual (315).

**Anotado, sin corregir:**
- **O1.** Entre 700 y 1279 px la franja crece: a 1100 px, de 117 a 141; a 768 px, de 182 a 222. Cabe el botón nuevo.
- **O2.** Regenerar la fotografía cuenta como «1 cambio aplicado» (es un paso de deshacer), pero no está en la lista ni en los archivos. Es lo que pidió la ficha (`porDeshacer`); lo decide el equipo.
- **O3.** La columna Laboratorio parte desmarcada, como en la app antigua: con solo una sala marcada, un paralelo que ahí tiene laboratorio sale con la fila sin horarios.

**Sin comprobar:** abrir los archivos en Excel o Google Sheets, lector de pantalla, otros navegadores y una planilla grande.
