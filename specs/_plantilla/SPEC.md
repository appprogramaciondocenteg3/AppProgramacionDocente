# Plantilla de especificación por funcionalidad

Copia este archivo a specs/<funcionalidad>/SPEC.md. Completa cada sección con el equipo. Cuando falte una decisión académica, deja la pregunta y quién la resolverá.

## Encargo
- Funcionalidad y responsable:
- Sesión (id; su ficha está en `docs/sesiones/<id>.md`) y tipo (paridad, regla confirmada, API, interfaz u operación):
- Tarjeta de GitHub Projects (si el equipo la usa; no es el tablero de `docs/HOJA-DE-RUTA.md`):
- Usuario, situación concreta y decisión que necesita tomar:
- Estado: borrador / en revisión con Ignacio / acordada.
- Fecha y resultado de la revisión:

## Comportamiento actual y cambio solicitado
Describe un ejemplo observado en la app de Sheets. Indica hoja y rango o archivo y función (ver docs/INVENTARIO.md y docs/HANDOFF.md). Explica qué comportamiento se conserva, cuál propone cambiar el equipo y qué queda fuera de esta entrega.

## Datos e interfaces
Identifica entradas, salidas, archivos y módulos involucrados (backend/motor, backend/app, frontend). Para archivos importados, indica columnas, identificadores y unidades. Para una interfaz compartida, incluye un ejemplo con datos inventados y señala quién produce y quién consume esos datos.

## Funciones antiguas que cubre
Lista las filas de docs/INVENTARIO.md que esta funcionalidad porta.

## Reglas y decisiones abiertas
Clasifica cada regla como obligatoria, preferencia o pendiente de decisión. Explica lo que verá el usuario si se incumple y qué operaciones seguirán disponibles. Para indicadores, define la unidad, la población y un ejemplo calculado a mano. Para simulaciones, registra semilla y réplicas cuando influyan en el resultado.

## Criterios de aceptación
Escribe casos observables con la forma «Dado …, cuando …, entonces …». Incluye un caso normal y un caso límite relevante. Para la importación, por ejemplo, acuerden qué debe mostrar la app y qué debe pasar con la carga si el campo semestre contiene el nombre de un profesor.

## Verificación de punta a punta
Describe qué archivo de prueba abre el profesor, qué acción realiza y qué resultado exacto permite comprobar que funcionó. Cuando se conserve una regla de la app actual, compara ambas versiones con las mismas entradas (prueba de paridad).

## Entrega
Anota las comprobaciones realizadas, sus resultados, las diferencias pendientes y la persona que revisó el cambio.
