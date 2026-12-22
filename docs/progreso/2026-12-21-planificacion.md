# 2026-12-21 · Samuel Astudillo (planificación; asignada por reparto del equipo) · claude/dreamy-babbage-yohuox (segunda lectura de la 16i)
Solo documentos. No cambia `frontend/`, `backend/` ni `legacy/`.
- Hecho:
  - **Segunda lectura de la 16i** contra su ficha, su SPEC, el código y la API: sin nada grave ni correcciones. Cinco hallazgos menores, en specs/interfaz-profesores («Revisión de planificación») y en las fichas nuevas.
  - **Sesiones nuevas:** 13h (pedidos cortos a la API de agregar una clase y de profesores) y 16j (las pantallas los usan y se cierra lo menor de las revisiones). Estaban anotadas «sin ficha» en «Qué sigue»; con la 16i hecha, eran lo único que no espera una decisión.
  - **Preguntas:** MOCKUP 5, D2 y V-12 llevan una propuesta de la planificación.
  - «Qué sigue», hitos e `HISTORIAL.md` al día.
- Verificado: el PR 77 (16i, con su revisión) está fusionado y el CI de `main` pasa (6 de 6). En local, sobre `main`: `pytest`, 1918 pasan y 1 se omite; `npm test`, 453 pasan; `npm run build`. Con el servidor real y `fixtures/importacion-a`, en Chromium: generar la predicción desde su pantalla, las cuatro pantallas sin errores de consola ni respuestas 4xx, fijar las horas por bloque, corregir un profesor dos veces y deshacer. `python3 tools/revisar_documentos.py`: todo calza.
- Sigue: la 13h y después la 16j; la 13d, si se sabe lo de su «Necesita antes».
- Bloqueado: la 13c2 y la 16g esperan MOCKUP 5; Rendimiento, D2; la 15, V-12. Sin comprobar: los cinco hallazgos salen de leer el código, no de ejecutarlo; el bloqueo por un profesor con dos clases a la vez no se repitió en este recorrido (lo comprobó la revisión de la sesión); lectores de pantalla.
