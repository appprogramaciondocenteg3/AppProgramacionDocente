# ESTADO del proyecto

Foto al 2026-12-24, sobre `main` en `0aaa4a2`. Fuentes: `docs/INVENTARIO.md`, `docs/progreso/` (`docs/PROGRESO.md` es solo su índice y llega hasta el 2026-12-16), `docs/HOJA-DE-RUTA.md` y git. **[medido]** = comprobado al escribir esto; lo demás sale de los documentos. Todo se ha probado con datos inventados.

## 1. Lo hecho

La app web reemplaza a la de Google Sheets: importa la planilla, predice inscripciones, muestra la semana, mueve y edita clases viendo antes los choques, diagnostica, exporta, y archiva escenarios en una base histórica que se consulta con SQL. Pide ingreso, con cuentas de administrador y de lector.

| Qué | Cifra |
|---|---|
| Sesiones del tablero | 55 de 57 hechas; las otras 2 están pospuestas |
| Funciones del código antiguo | 537: 212 con paridad, 96 portadas o probadas sin paridad, 122 que no se migran, 4 que pasan a pruebas y 103 pendientes |
| Pruebas del backend [medido] | 2533 pasan, 1 se salta (necesita la copia real, solo local) |
| Pruebas del frontend [medido] | 752 pasan, en 35 archivos |
| Paridad [medido] | 292 afirmaciones del código antiguo sin fallas; 112 de 112 cifras de referencia; 21 archivos esperados se regeneran sin cambios |
| Historial [medido] | 245 commits sin contar fusiones, desde el 2026-12-09; ningún PR abierto; CI de `main` en verde |
| Velocidad del motor (26 000 alumnos simulados) | mover: de 7,8 a 2,3 s; verificar un destino: de 14,6 a 5,1 s |

**Las 103 pendientes** son 50 de interfaz y 53 de motor o API. De estas 53, 46 son de la evaluación de la función objetivo, pospuesta. Las 50 de interfaz no son una medida fiable de lo que falta: hay filas sin actualizar (la de `pintarGrilla` aún pide el rayado de bloques, que ya se hizo).

**Falta:** las pantallas para cargar alumnos por periodo y para las consultas guardadas. Las dos funciones ya están en la API.

## 2. Lo que se probó y no funcionó

| Qué pasó | Qué se hizo |
|---|---|
| Un prototipo completo (PR 1, 2026-12-09, 27 commits) se cerró sin fusionar; el motivo no está registrado | Se partió de nuevo por sesiones, cada una con su prueba de paridad |
| Tres ramas en paralelo editaban los mismos documentos: 12 conflictos | Una ficha y una entrada de progreso por sesión |
| El CI se quedó sin minutos con el repositorio privado | Repositorio público, autorizado por el profesor |
| El primer CI falló: el orden con `NaN` depende de la versión de Node | Ese caso quedó como valor escrito; el CI prueba Node 22 y 26 |
| «Generar predicción» falló con el servidor real, aunque pasaba las pruebas y la revisión: las respuestas de prueba estaban escritas a mano | Corregido; la revisión de interfaz ahora usa el servidor real |
| Un texto con un carácter Unicode inválido se guardaba y dejaba el escenario dando error 500 | Corregido; ahora se rechaza con 422 |
| Una prueba de la consola SQL fallaba con SQLite 3.55 | Corregido en la consola |

**Se evaluó y se descartó:** duplicar el cálculo en TypeScript o correrlo en el navegador, y memorizar alumnos repetidos para ir más rápido (cambiaría resultados). Verificar varios destinos en paralelo quedó como propuesta.

**Todavía sin probar** (no es que haya fallado):
- la IA con la API real: solo se usó una simulada;
- la importación completa con la planilla real: no hay ningún resultado registrado;
- los tiempos de mover y verificar en el servidor;
- Safari, Firefox y un celular real.

La sesión Despliegue y el arreglo de «Cambiar la contraseña» (PR 112) no tienen revisión independiente registrada.

## 3. Dónde está todo y cómo correrlo

| Qué | Dónde |
|---|---|
| Motor de cálculo · API | `backend/motor/` · `backend/app/` |
| Interfaz | `frontend/src/app/` |
| Código antiguo (solo lectura) | `legacy/` |
| Resultados de referencia | `tools/paridad/esperados/` |
| Mediciones de velocidad | `specs/rendimiento/` (`SPEC.md` y `medir.py`) |
| Reglas, verificación y revisión de cada función | `specs/<funcionalidad>/SPEC.md` |
| Datos inventados | `fixtures/` |
| Servidor: instalar, actualizar, respaldar | `deploy/README.md` |
| Plan · preguntas abiertas | `docs/HOJA-DE-RUTA.md` · `docs/PREGUNTAS.md` |

Requisitos: Python 3.12 o superior y Node 22.22.3 o superior. Backend, desde la raíz:

```bash
cd backend
python -m venv .venv && .venv/bin/python -m pip install -e ".[dev]"
.venv/bin/python -m pytest                          # unos 5 minutos
export ESCENARIOS_DIR=~/escenarios-pucv BD_RUTA=~/bases-pucv   # fuera del repositorio
.venv/bin/python -m app.cuentas                     # una vez: crea tu cuenta
.venv/bin/python -m uvicorn app.main:app --reload   # http://127.0.0.1:8000
```

Interfaz, en otra terminal y con el backend levantado:

```bash
cd frontend && npm ci
npm test -- --watch=false
npm start                                           # http://localhost:4200
```

Paridad y documentos, desde la raíz:

```bash
node tools/paridad/run-tests-pf.js
node tools/paridad/comparar-handoff.js
python3 tools/revisar_documentos.py
```

## 4. Plan, en orden

1. **PRIMERO AL VOLVER: poner al día el servidor.** Mirar `deploy/estado.sh`. Si falta, correr `deploy/actualizar.sh --forzar`, crear la cuenta con `deploy/cuenta-admin.sh`, designar al administrador principal con `deploy/cuenta-admin.sh principal`, y activar el respaldo con `deploy/instalar-cron.sh && deploy/respaldar.sh`. Las bases cambian de versión: no se vuelve atrás sin restaurar un respaldo. *Listo cuando* se puede entrar y `deploy/respaldar.sh --comprobar` pasa.
2. **Probar la IA de verdad.** Comprobar que el servidor llega a la API, poner la llave directamente en él (`deploy/README.md`, «La llave de la IA») y probar las seis preguntas de ejemplo del profesor. *Listo cuando* se sabe qué tan buenos son los scripts y cuánto cuestan.
3. **Probar la importación con la copia real, solo en local.** Correr `tests/test_importacion_copia_local.py` con `IMPORTACION_COPIA_REAL`, y conseguir los encabezados exactos de la hoja de alumnos. Al repositorio no se sube nada de esto.
4. **Hacer las dos pantallas que faltan,** una por sesión y con su ficha: primero cargar alumnos; después, consultas guardadas, cuando el profesor diga quién puede compartirlas.
5. **Hacer la primera carga real en el servidor y medir los tiempos.** Antes, decidir si se guarda una copia del respaldo fuera del servidor. Con los tiempos se decide si conviene acelerar «verificar», que podría bajar de 5,1 a 2,5 s.
