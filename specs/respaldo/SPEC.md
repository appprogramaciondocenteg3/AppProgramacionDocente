# SPEC · Respaldo de los escenarios y de las bases

## Encargo
- Funcionalidad y responsable: respaldar, comprobar y restaurar los datos del servidor. Sofía.
- Sesión: Respaldo (`docs/sesiones/respaldo.md`), tipo operación.
- Usuario y situación: quien opera el servidor. Un archivo se borró o se dañó, y hay que volver a como estaba ayer sin perder lo demás.
- Estado: acordada en lo que decide el equipo (Sofía, 2026-12-23); con lo marcado [PROP] la revisión está de acuerdo; falta que lo confirme el equipo.

## Comportamiento actual y cambio solicitado
La app antigua vivía en Google Sheets, que guarda el historial de versiones solo: no hay función que portar. En el servidor, hasta hoy, nada respalda `~/programacion-docente-datos/escenarios` ni `bases` (`app.db`, `datos.db`), y eso frena la primera carga real (specs/despliegue, pregunta 3).

**Fuera de esta entrega:** llevar respaldos fuera del servidor (decisión del equipo), borrar escenarios desde la app y restaurar con un botón.

## Decisiones

| Tema | Decisión | Quién |
|---|---|---|
| Cada cuánto | Una vez al día, a las 03:47, antes de la actualización de las 04:17. Se puede perder hasta un día de trabajo | Equipo (Sofía), 2026-12-23 |
| Cuántos | Los de 30 días. Al cumplirlos se borran | Equipo (Sofía), 2026-12-23 |
| specs/escenario, pregunta 7 | Los escenarios se conservan hasta que un administrador los borre desde la app. Ningún script los borra. Esa función todavía no existe | Equipo (Sofía), 2026-12-23 |
| Dónde | `~/programacion-docente-datos/respaldos` (`RESPALDOS_DIR`), nunca dentro del repositorio. Carpeta 700, archivos 600 | [PROP] |
| Excepción al plazo | El último respaldo completo no se borra aunque pase de 30 días. Si el respaldo lleva tiempo fallando, borrarlo dejaría el servidor sin ninguno | [PROP] |
| Restaurar | A una carpeta nueva. Ponerla en uso son pasos a mano, con la app detenida (`deploy/README.md`) | [PROP] |

**Lo que no cubre:** los respaldos están en el mismo disco. Sirven si se borra o se daña un archivo, no si se pierde la máquina (pregunta 1).

**Datos personales:** un dato borrado de la app, también un RUT (V-26), sigue en los respaldos hasta 30 días más.

## Datos e interfaces
`deploy/respaldo.py` usa solo la biblioteca estándar y no importa `app`: funciona aunque la app no arranque. Lee `ESCENARIOS_DIR`, `BD_RUTA`, `RESPALDOS_DIR` y `RESPALDOS_DIAS`, que le pasa `deploy/respaldar.sh`.

Un respaldo es `respaldo-AAAA-MM-DD-HHMMSS.tar.gz`, con la hora del servidor:

- `escenarios/<id>.json`: cada archivo tal cual. La app los reemplaza con `os.replace`, así que una lectura siempre ve una versión entera. Los `.tmp` no se copian.
- `bases/<nombre>`: **toda** base de `BD_RUTA`, sin nombrarlas: los `*.db` y cualquier otro archivo con la cabecera de SQLite. Se copian con `Connection.backup`, que incluye lo que está en el `-wal`. La copia queda en un solo archivo, y debe pasar `integrity_check` y `foreign_key_check`.
- `manifiesto.json`: `formato` (1), `creado`, `archivos` (tamaño y sha256 de cada uno) y `fallas`.

Se arma en una carpeta temporal de `RESPALDOS_DIR` y aparece con un cambio de nombre: no queda ninguno a medias. Lo que dejó un proceso que murió se borra en la corrida siguiente.

## Reglas
1. (Obligatoria) Si `BD_RUTA` no está definida, no existe o está vacía, se respaldan los escenarios y no es un error.
2. (Obligatoria) Si un archivo falla, se respalda lo demás, el nombre termina en `-incompleto.tar.gz`, `fallas` dice cuál y el script sale con error. Un escenario que no es JSON válido se copia igual y cuenta como falla, y una base con claves foráneas sin destino, también; una base dañada o sin tablas no se copia. Un `*.json` o `*.db` que no es un archivo (un enlace roto) es una falla.
3. (Obligatoria) Los mensajes y el registro dicen cantidades, nombres de archivo, tamaños y fechas, nunca contenido.
4. (Obligatoria) Después de crear un respaldo se comprueba: se extrae, calzan los archivos y sus sha256, los JSON se leen y las bases pasan las dos revisiones, salvo las claves sin destino ya anotadas en `fallas`.
5. (Obligatoria) Restaurar se niega si la carpeta de destino tiene algo o está dentro del repositorio.
6. (Obligatoria) Se cambian las carpetas enteras, no archivos sueltos: un `-wal` anterior junto a una base restaurada la dañaría.

## Criterios de aceptación
1. Dada la app escribiendo escenarios y cuentas, cuando corre el respaldo, entonces termina completo, y lo restaurado lo leen el almacén de escenarios y las dos bases de la app.
2. Dada una base con otro nombre en `BD_RUTA`, entonces también se respalda.
3. Dado un servidor sin `BD_RUTA`, entonces el respaldo tiene los escenarios y sale bien.
4. Dada una base dañada, entonces lo demás se respalda, el nombre dice `-incompleto` y la salida es de error.
5. Dado un respaldo alterado o cortado, cuando se comprueba, entonces la salida es de error.
6. Dado un respaldo de 30 días y otro de 29, cuando se crea uno nuevo, entonces solo se borra el primero.
7. **Caso límite:** dado un único respaldo completo de 40 días y uno nuevo incompleto, entonces el de 40 días se conserva.
8. Dada una carpeta de destino con archivos, cuando se restaura, entonces se niega y no cambia nada.

## Verificación de punta a punta
Con un `HOME` temporal y datos inventados: el sitio con uvicorn, una cuenta y un escenario; `deploy/respaldar.sh` mientras se escribe; borrar los datos; restaurar siguiendo la guía; entrar con la misma cuenta y abrir el mismo escenario.

## Preguntas
1. (Equipo) ¿Se guarda una copia fuera del servidor, y dónde? Tendría datos reales. No frena la primera carga si el equipo acepta el riesgo de perder la máquina.
2. (Equipo) ¿Qué sesión hace la función para que un administrador vea y borre escenarios? Hoy la API no los lista ni los borra. Mientras tanto se acumulan: 1,6 MB cada uno con una réplica usual, hasta 15 MB con 200.
3. (Equipo, de la revisión) Si el respaldo falla entero (disco lleno, por ejemplo), no se borra ningún vencido: con RUT, pasarían de los 30 días todos y no solo el último completo. ¿Se borran igual? Recomendación: sí. El último completo se conserva de todas formas, y además libera espacio.
4. (Equipo, de la revisión) Si una base que ayer estaba hoy no está, el respaldo sale completo (regla 1). En 30 días ninguno la tendría, sin aviso. ¿Debe contar como falla? Recomendación: sí para las bases, que nunca se borran; no para los escenarios, que un administrador sí podrá borrar.

## Entrega
- Pruebas: `backend/tests/test_respaldo.py` (28; 11 de la sesión y 17 de la revisión): los criterios 1 a 8, los permisos, el comando y los scripts con un `HOME` temporal.
- De punta a punta, hecha el 2026-12-23 en el contenedor con los scripts reales, `TUNEL=0` y un `crontab` falso: tres respaldos mientras se importaban unos 20 escenarios por segundo, los tres completos (39, 63 y 87 escenarios); restaurado con los pasos de la guía, se entró con la misma cuenta y se abrió el mismo escenario. `instalar-cron.sh` dos veces no duplica y `--quitar` conserva la tarea ajena.
- `shellcheck`: solo los avisos que ya tenían los demás scripts.
- **Sin comprobar:** servidor-ignacio, y el tamaño y la duración con datos del porte real.
- Revisión: hecha el 2026-12-23, abajo.

## Revisión

Hecha el 2026-12-23 en otro chat (`docs/progreso/2026-12-23-respaldo-revision.md`), con datos inventados y un `HOME` temporal. **No se encontró un respaldo a medias que pasara por completo, ni un borrado del último completo con el reloj bien.** Todo lo corregido se reprodujo antes y tiene prueba, salvo la guía, que se probó corriéndola.

**Corregido**
- **H1 (alta). Una carpeta de respaldos imposible dejaba la app caída.** `comun.sh` la creaba, y con `set -e` morían también `iniciar.sh`, `actualizar.sh` y `estado.sh`. Con `RESPALDOS_DIR` en una ruta que no se puede crear, la app no volvía a levantarse. Ahora la crea `respaldo.py` y solo falla el respaldo.
- **H2 (alta). Un solo archivo raro dejaba al servidor sin ningún respaldo.** Un escenario con un nombre que no es UTF-8, o un JSON muy anidado, cortaban todo con una excepción, cada día.
- **H3 (media). La guía de restaurar podía dejar la app sin cuentas.** Con un respaldo sin bases, el paso 3 ponía en uso una carpeta vacía. Ahora avisan la guía y `--restaurar`. Además: el paso 2 espera a una actualización en curso, que volvía a levantar la app; el paso 3 no deja la terminal en otra carpeta si falla, y se explica cómo volver atrás.
- **H4 (media). Una base con una clave foránea sin destino no se respaldaba nunca,** aunque se lee entera. Ahora se copia y el respaldo queda incompleto.
- **H5 (media). Salía «completo» con algo que faltaba:** un `app.db` de 0 bytes (para SQLite es una base válida) y un enlace roto.
- **H6 (media). Un nombre raro en la carpeta de respaldos frenaba el borrado:** una fecha imposible o una carpeta con nombre de respaldo. Los vencidos, con RUT, se quedaban.
- **H7 (baja). Con un respaldo de fecha futura** (reloj mal puesto), el último completo de verdad perdía su protección y `estado.sh` no avisaba nada.
- **H8 (baja).** `--comprobar` extraía los datos junto al archivo, que podía estar en el repositorio; ahora, en `RESPALDOS_DIR`. Un byte cambiado podía terminar en un error de Python en vez del mensaje. Un `RESPALDOS_DIR` vacío se rechaza. Si el último es incompleto, `estado.sh` dice de cuándo es el último completo.

**Comprobado, sin cambios**
- **Disco lleno** (discos de 5, 15, 25 y 45 MB): error o `-incompleto`, sin temporales y sin borrar el vencido. **`SIGKILL`** en tres momentos: queda solo la carpeta temporal (700) y la borra la corrida siguiente. **Dos corridas a la vez** y una comprobación: esperan su turno.
- **WAL:** seis copias de una base de 300 MB mientras se escribía sin pausa (5.643 escrituras en total): todas consistentes, ningún error y la escritura más lenta, 98 ms (5 ms sin respaldo).
- **Restaurar** con los comandos de la guía, ya corregida, tras dañar la base y un escenario: misma cuenta y mismo escenario. También volver atrás y repetir el paso 3.
- **Scripts:** `PATH` mínimo, un `config.env` sin las variables nuevas, `instalar-cron.sh` dos veces y `--quitar`: las tareas ajenas quedan igual.
- **Privacidad:** carpetas 700 y archivos 600, también los temporales y con `umask 0`. Los mensajes y `respaldo.log` tienen nombres, tamaños y tipos de error, nunca contenido.

**Las pruebas:** se rompió el código en 44 puntos. Las 11 de la sesión no notaban, entre otros, quitar `integrity_check`. Con las nuevas queda un cambio sin detectar: aceptar otro número de `formato`, que hoy es uno solo.

**Las propuestas [PROP]:** de acuerdo con las tres.
- **Conservar el último completo pasados los 30 días:** sin él, un respaldo que falla un mes deja al servidor sin nada. Solo se alarga mientras falla: el siguiente completo lo reemplaza. El costo es un RUT guardado más tiempo si nadie mira, y nadie recibe un aviso; por eso `estado.sh` dice ahora su fecha.
- **Dónde quedan** y **restaurar a mano en una carpeta nueva:** sí. La pregunta 1 sigue abierta.

**Anotado, sin cambios**
- H9 (baja). Un respaldo necesita por un momento espacio para una copia comprimida y otra sin comprimir, en el disco de la app. Si lo llena, la app no puede guardar mientras dura.
- H10 (baja). Con el reloj adelantado más de 30 días, una corrida borraría todos menos el nuevo.
