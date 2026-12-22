# 2026-12-22 · Claude Code (planificación) · claude/brave-bell-nbla9d (respuestas escritas de Ignacio: registro, IA, alumnos y script)
Solo documentos. No cambia código. No se tocaron las fichas ni las filas de la 13d y la 16g, que están en curso.
- Hecho:
  - **Respuestas de Ignacio, por escrito,** en HANDOFF §13: V-15 (se registra a la persona, visible solo para administradores), V-25 (`claude-haiku-5-5` con razonamiento medio, permiso dado, tope de unos US$10 al mes que se pueda cambiar, y seis ejemplos de consulta), V-26 (el RUT es la primera columna; «los mejores», por Prom. Ponderado dentro de cada carrera y año de ingreso) y V-06 (llegó el script de K1; no hace falta usarlo). ARQUITECTURA A7 y la regla 9 de «Base histórica (A19)».
  - **Fichas ajustadas:** BD1 (los ejemplos), BD2 (promedio y año de ingreso), BD4 (ya no espera V-15), BD5 (modelo, tope y dónde va la llave), 16k (parte de la rama de la 13d), 16m, Respaldo (toda base de `BD_RUTA`) y Scraping (pospuesta).
  - **Preguntas:** salen V-15, V-25 y V-26; entran Histórico 6 (cómo se sabe que un alumno egresó, para Ignacio), 7 (de dónde salen los inscritos reales por paralelo) y 8 (los encabezados de la copia anonimizada), y V-06 pasa al equipo.
  - «Qué sigue», el tablero (BD4, BD5 y Scraping) y el historial del plan.
- Verificado: `python3 tools/revisar_documentos.py`, todo calza. No se corrieron `pytest` ni `npm test`: no cambia código.
- Sigue: la revisión de la 13d y la 16k desde su rama; cerrar la 16g; Respaldo. La BD1, cuando la 13d esté en `main`.
- Bloqueado: nada. Sin comprobar:
  - La 13d guarda el rol en `autorizadoPor`; con V-15 respondida debe guardar a la persona. Se avisa a ese chat: su ficha no se editó.
  - El script de K1 y la copia anonimizada de alumnos no están en el repositorio: lo que se anotó del script sale de leerlo una vez; los encabezados de la copia no se vieron.
  - La llave de la API no se recibió ni se guardó en ningún lado.
