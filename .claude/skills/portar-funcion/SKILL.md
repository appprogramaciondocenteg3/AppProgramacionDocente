---
name: portar-funcion
description: Portar una o más funciones del código antiguo (legacy/) al motor en Python o a la interfaz en Angular, con su prueba de paridad. Úsala cuando la tarea sea migrar funciones listadas en docs/INVENTARIO.md.
---

# Portar funciones del código antiguo

1. **Ubicar.** Busca cada función en `docs/INVENTARIO.md`: origen (archivo:línea), destino y sección del HANDOFF. Si el destino dice «revisar destino» o «decisión pendiente», detente y pregunta.
2. **Leer.** Lee el original completo en `legacy/` y las funciones que llama. Lee solo la sección del HANDOFF indicada. Anota cualquier diferencia entre el código y el HANDOFF: manda el código, y la diferencia se reporta.
3. **Planificar.** Si toca más de un archivo, propone un plan en modo plan antes de escribir.
4. **Fijar el comportamiento.** Si no existe, genera el resultado esperado con el código antiguo (`tools/paridad/`) para un caso de `fixtures/`. Escribe primero la prueba en `backend/tests/`, que debe fallar.
5. **Portar.** Traduce sin «mejorar»: mismos órdenes, mismos desempates, mismo redondeo, mismas rarezas (HANDOFF §5.6 y §10, B-01 a B-03). En el docstring: `Origen: <archivo> › <función>`. Si algo parece un error del original, consérvalo y anótalo en el SPEC como pregunta para Ignacio.
6. **Verificar.** Corre las pruebas y muestra la salida. La prueba de paridad exige igualdad exacta.
7. **Cerrar.** Actualiza el estado de cada fila en `docs/INVENTARIO.md` (`portada`, `probada` o `con paridad`) y agrega tu entrada en `docs/progreso/` (un archivo nuevo; formato en su README). No edites el resumen del inventario.
8. **Segunda mirada.** Sugiere pedir una revisión en una sesión nueva que vea solo el cambio, el original y el criterio de paridad.

Esta skill es para las sesiones de paridad. Una regla confirmada por Ignacio que cambia el comportamiento antiguo no se «porta»: va como modo aparte en su sesión RC (`docs/sesiones/`), con casos calculados a mano en el SPEC y sin tocar el modo antiguo ni los esperados.
