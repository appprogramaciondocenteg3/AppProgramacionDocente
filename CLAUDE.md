# Programación Docente PUCV — app de horarios

Migración de la app de horarios de Google Sheets/Apps Script a una app web.
Stack confirmado con Ignacio (bitácora 07-12-2026): Angular + TypeScript (frontend/), FastAPI + Python (backend/), datos importados desde CSV o XLSX.

## Comandos
- Pruebas del motor: `cd backend && pytest` (la primera vez: `pip install -e ".[dev]"`; detalle en `backend/CLAUDE.md`)
- Servidor: `cd backend && uvicorn app.main:app --reload` (pide `ESCENARIOS_DIR` y `BD_RUTA`, carpetas fuera del repositorio, y una cuenta: `python -m app.cuentas`; detalle en `backend/CLAUDE.md`)
- Frontend: `cd frontend && npm start` (con el servidor levantado) · pruebas: `npm test -- --watch=false` (la primera vez: `npm ci`; detalle en `frontend/CLAUDE.md`)
- Resultados esperados del código antiguo: ver `tools/paridad/README.md`
- Comprobar que el tablero, las fichas y las preguntas calzan: `python3 tools/revisar_documentos.py` (también lo corre el CI)
- Regenerar el inventario: `python3 tools/generar_inventario.py legacy/apps-script-2026-12-07 > docs/INVENTARIO.md` (sobrescribe los estados: úsalo solo si cambia legacy/)

## Reglas
- Responde en español.
- La base histórica en SQLite la aceptó Ignacio el 2026-12-22 (ARQUITECTURA A19). Están hechas las cuentas (`app.db`, 13d), el archivado de un escenario (`datos.db`, BD1), la consola (BD3), la IA en la API (BD5), listar y borrar escenarios (BD6), los alumnos por periodo (BD2) y las consultas guardadas (BD4); faltan las pantallas para cargar alumnos y para las consultas guardadas, que no tienen ficha (PREGUNTAS, Histórico 10).
- Solo datos inventados (en fixtures/). Nunca datos reales de alumnos, profesores ni de la planilla en el repositorio ni en GitHub Pages. El RUT se guardará solo en la base del servidor (HANDOFF V-26): nunca en el repositorio, en un aviso ni en un pedido a la IA.
- **El repositorio es público** desde el 2026-12-17: lo autorizó Ignacio, porque el CI se quedó sin minutos en privado (ARQUITECTURA A16). Está decidido: no lo vuelvas a preguntar ni propongas volverlo privado. Todo lo que se sube lo ve cualquiera, también el historial, los mensajes de commit, los PR y sus comentarios: ahí no van datos reales, contraseñas, llaves, la dirección del servidor ni la URL de la app.
- `legacy/` es de solo lectura (un hook lo impide): es la referencia del comportamiento actual.
- Las reglas de negocio están en `docs/HANDOFF.md`. Léelo por secciones, no entero. Si una regla no está clara o choca con el código antiguo, no la inventes: anótala como pregunta para Ignacio en el SPEC.
- Al documentar una regla, indica si es comportamiento observado, propuesta o decisión confirmada por Ignacio.
- Una funcionalidad por sesión, con su SPEC en `specs/<funcionalidad>/SPEC.md` (plantilla en `specs/_plantilla/`). Para cambios de varios archivos, usa el modo plan primero.
- Cada sesión es un chat nuevo, sin memoria de los anteriores. Al empezar: `git fetch`, y mira los PR abiertos y las ramas sin fusionar (`git branch -r --no-merged origin/main`): si alguno ya hace tu sesión o toca sus archivos, para y avisa. Lee tu ficha, `docs/sesiones/<id>.md`, lo que indica en «Lee antes», lo que te dejaron otras sesiones (`grep -rnE "Para la.*\b<id>\b" docs/sesiones/`) y «Qué dejó» de las fichas de las que dependes. No leas enteros `docs/HANDOFF.md` ni `docs/INVENTARIO.md`, ni recorras `docs/progreso/`. Si no te dicen qué sesión es, pregunta.
- Al portar una función: lee su original en legacy/ y su fila en `docs/INVENTARIO.md`. No está terminada hasta que pase su prueba de paridad. Para el procedimiento completo, usa la skill `portar-funcion`.
- Al cerrar una sesión, además del código y de tu SPEC, toca **solo estos documentos**: tu ficha (`docs/sesiones/<id>.md`: «Qué dejó», «Para las siguientes» y «Preguntas que deja»), tu fila del tablero de `docs/HOJA-DE-RUTA.md`, un archivo nuevo en `docs/progreso/`, el estado de tus filas en `docs/INVENTARIO.md` y, si corresponde, la fila de tu módulo en «Módulos del motor» de `docs/ARQUITECTURA.md` y el `CLAUDE.md` de tu carpeta. No edites la ficha de otra sesión, `docs/PREGUNTAS.md` ni el `README.md`: lo que otra sesión deba saber va en tu ficha, en «Para las siguientes». El detalle está en `docs/HOJA-DE-RUTA.md`, «Cómo se usa». Deja el código funcionando, sin nada a medio hacer.
- Un commit para la sesión y otro para cada revisión independiente.
- **Pregunta quién está trabajando.** La cuenta de Claude y la de GitHub son del equipo: sin el nombre no se sabe quién hizo qué. Al empezar una sesión, una revisión o una planificación, y antes de tu primer commit, pregunta el nombre del integrante si el mensaje no lo dice; no lo deduzcas del correo ni de otra entrada. Escríbelo igual que en `docs/progreso/README.md` («Nombres»). Va en dos lugares, de donde lo lee la bitácora de cada uno: la primera línea de tu entrada de `docs/progreso/` (nunca «Claude Code» en ese lugar) y una línea `Integrante: <nombre>` al final de cada mensaje de commit.

## Arquitectura
- `backend/motor/` es lógica pura: sin E/S, sin FastAPI, sin leer archivos. Recibe y devuelve estructuras de datos. Módulos de menos de 400 líneas.
- `backend/app/` (API) solo traduce HTTP ⇄ motor e importa archivos.
- Las cifras de alumnos se guardan en alumnos simulados; la interfaz divide por las réplicas (R) para mostrarlas.
- `frontend/` se organiza por funcionalidad (decisión del equipo, ARQUITECTURA A12); las convenciones que debe seguir cada sesión están en `frontend/CLAUDE.md`.
- Decisiones de arquitectura y las que siguen abiertas: `docs/ARQUITECTURA.md`.

## Trampas conocidas
- La paridad exige reproducir mulberry32 con aritmética de 32 bits, órdenes estables, el orden de iteración de objetos de JS y el redondeo de JS (`Math.round` sube los .5; `round` de Python redondea al par). Ver HANDOFF §5.6.
- Normalización (HANDOFF §10, B-01 a B-03): el modo `"antiguo"` de `motor/catalogo/normalizacion.py` reproduce las rarezas tal cual (G-03) y sigue por defecto; no lo corrijas. La lectura corregida es el modo `"v09"` (Sesión RC1, specs/normalizacion-corregida): la app la pide de forma explícita (`leer_paralelo`, o `modo="v09"`), y `ParaleloInvalido` (`FIN100-1401`) es un error de datos que la importación salta con aviso. Desde la Sesión RC1b (specs/modo-corregido-motor) el modo llega a todo el motor: viaja en la configuración (`modoNormalizacion`, `siglasConGuion`; ausentes = antiguo, fuera de `config_por_defecto()`) y el catálogo registra con qué se armó. Fuera de `normalizacion.py`, no llames a las cuatro funciones sin modo: usa `Normalizacion` (`normalizacion_de(catalogo)` o `normalizacion_de_config(config)`), y a las funciones con `normalizacion=` pásaselo siempre; `tests/test_llamados_con_modo.py` lo comprueba (también con alias y `getattr`).
- Una regla confirmada por Ignacio que cambia el comportamiento antiguo (V-07, V-09, V-21, V-23, V-24…) no se aplica sobre el código portado: entra como modo aparte en su sesión RC (`docs/sesiones/`). El modo antiguo sigue por defecto en el motor, y ninguna prueba de paridad ni archivo de `tools/paridad/esperados/` cambia (ARQUITECTURA A10).
- No uses `innerHTML` ni `bypassSecurityTrust*` con datos importados (XSS). El código antiguo lo hace; la versión nueva no.
