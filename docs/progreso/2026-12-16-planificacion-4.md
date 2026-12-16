# 2026-12-16 · planificación · claude/dreamy-babbage-yohuox (después de las Sesiones RC4 y 16c3)
Solo documentos. No cambia `backend/`, `frontend/` ni `legacy/`.
- Hecho: «Qué sigue» al día: lista la 16c2 y, después, la 16f, que ya no espera a nadie; en el backend, RC3 o RC5 y la 13d. Las seis preguntas de la RC4 pasan a `docs/PREGUNTAS.md` (cuatro para Ignacio, dos para el equipo), y la 13c tiene anotado lo que la RC4 le deja. Fichas 16c2, 16d y 16f con sus dependencias al día. Árbol del frontend de `docs/ARQUITECTURA.md` y `README.md` con lo que agregó la 16c3.
- Verificado: los PR 45 (RC4) y 46 (16c3) están fusionados con su revisión, y el CI de `main` pasa (6 de 6). Ninguna de las dos tocó `legacy/`, `fixtures/` ni `tools/paridad/esperados/`. `python3 tools/revisar_documentos.py`: todo calza. El resumen de `docs/INVENTARIO.md` coincide con `tools/resumen_inventario.py`.
- Sigue: 16c2 en la interfaz; RC3 o RC5 en el backend.
- Bloqueado: la 13c sigue esperando tres respuestas del equipo; es lo único que falta para empezar el hito 2. Sin comprobar: nada.
