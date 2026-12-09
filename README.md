# App de horarios — Programación Docente PUCV

Herramienta para programar los horarios de la Escuela de Ingeniería Informática (PUCV): en qué bloque y sala va cada clase de cada paralelo, y quién la dicta. Estima cuántos alumnos tendrían choques de horario con una simulación de las inscripciones, y muestra el efecto de cada movimiento antes de aplicarlo.

Reemplaza a la app que hoy funciona dentro de Google Sheets con Apps Script (copia de referencia en `legacy/`).

**Estado:** en desarrollo (práctica verano 2027). **App publicada:** [link a GitHub Pages]. **Tablero:** [link a GitHub Projects].

**Equipo:** Felipe Aguilera, Sofía Mena y Samuel Astudillo, con el profesor Ignacio Araya.

## Cómo usarla

Prototipo v1 (solo con datos inventados; para probar, usa `fixtures/escenario-demo/`).

1. **Importar.** Elige los archivos del semestre: un CSV por tabla, un XLSX con una hoja por tabla, o el ZIP que exporta la app. Indica las réplicas (R, por defecto 20) y pulsa «Importar». Si algo bloquea, el informe dice en qué archivo, fila y columna.
2. **Ver la semana.** Arriba están las cifras por semestre: alumnos con choque, choques, ventanas y desbalance. A la izquierda se filtran las asignaturas por semestre (al inicio, el primero). Al centro está la semana de 7 bloques × 5 días.
3. **Mover una clase.** Pincha una clase. Cada bloque muestra cuánto cambiarían los alumnos con choque si la llevas ahí: verde si mejora, rojo si empeora, rayas ocre si hay avisos de profesor o de clave protegida (pasa el mouse para leerlos). A la derecha aparecen los mejores destinos sin avisos.
4. **Ver el efecto antes de aplicar.** Pincha un bloque: el panel muestra los cambios en alumnos con choque, choques y ventanas, los avisos y las salas libres. Elige la sala y pulsa «Aplicar y repartir de nuevo» (o «Mover de todos modos», si hay avisos). «Descartar» no cambia nada.
5. **Exportar.** «Exportar XLSX» o «Exportar CSV» descargan el horario modificado. **El horario vive en la memoria del servidor: si el servidor se reinicia, se pierde.** Exporta para conservarlo.

Ejemplo paso a paso con cifras exactas: `specs/prototipo-v1/SPEC.md`, «Verificación de punta a punta».

## Cómo correrla en local

Necesitas Python 3.12 o superior y Node 22.22, 24.15 o 26. No se instala nada globalmente.

Backend (primera vez):

```
cd backend
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]"     # macOS o Linux: .venv/bin/python
```

Frontend (primera vez):

```
cd frontend
npm ci
```

Para usarla, en dos terminales:

```
cd backend && .venv/Scripts/python -m uvicorn app.main:app --reload    # http://localhost:8000
cd frontend && npx ng serve                                            # http://localhost:4200
```

Abre http://localhost:4200. El servidor de Angular envía las llamadas a `/escenarios` al backend (`frontend/proxy.conf.json`).

Comprobaciones:

```
cd backend && .venv/Scripts/python -m pytest && .venv/Scripts/ruff check . && .venv/Scripts/mypy
cd frontend && npx ng test --watch=false && npx ng build
node tools/paridad/generar_esperados.mjs    # vuelve a calcular los esperados con legacy/ y comprueba que calzan
```

## Cómo actualizar los datos

Formato provisional [PROP] de los archivos CSV o XLSX: `specs/importacion/SPEC.md`. Está pendiente de revisar con Ignacio (V-02, V-03 y V-04 en docs/HANDOFF.md).

## Estructura del repositorio

| Carpeta | Contenido |
|---|---|
| `backend/` | API en FastAPI (`app/`) y motor de cálculo en Python (`motor/`) |
| `frontend/` | Interfaz en Angular |
| `specs/` | Una especificación por funcionalidad |
| `docs/` | Traspaso desde la app anterior, inventario de funciones, arquitectura y progreso |
| `legacy/` | Código de la app anterior, solo de referencia |
| `fixtures/` | Datos inventados para pruebas |
| `tools/` | Scripts del proyecto (inventario, paridad) |

## Qué falta y qué se descartó

[Completar a medida que se decida. Ver docs/ARQUITECTURA.md y docs/HANDOFF.md, «Vacíos y decisiones pendientes».]
