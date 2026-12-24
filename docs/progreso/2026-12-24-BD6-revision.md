# 2026-12-24 · Samuel Astudillo · sesion-bd6-escenarios-lista (revisión de la Sesión BD6)
Con Claude Code, en otro chat. Cambia `backend/app/escenarios/modelo.py`, `backend/tests/test_escenarios_lista.py` y documentos. Hallazgos en specs/escenarios-lista/SPEC.md, «Revisión». Samuel Astudillo también hizo la sesión.
- Hecho: un defecto corregido, con su prueba. Un archivo demasiado anidado botaba la lista de escenarios (500); ahora cuenta como ilegible.
- Hecho: una prueba para la validación del id. Al quitar esa validación, ninguna prueba de escenarios ni de histórico lo notaba en Linux. El código estaba bien.
- Verificado con el servidor levantado y datos inventados: el lector no borra ni quita (403); 26 formas de id, con `../` y codificadas, no tocan nada fuera de la carpeta; la versión equivocada da 409 y no borra; borrar deja iguales todas las filas de `datos.db`, también tras reiniciar; quitar deja a lo más una vigente por periodo, `foreign_key_check` limpio y ninguna fila suelta, también con 13 pedidos a la vez.
- Verificado además: 15 carreras entre borrar y archivar; un archivo guardado por el código de `main` se lista y se edita, y `main` abre el que queda; ocho cambios al código, de a uno: las pruebas vieron siete, y el octavo es la validación del id.
- `pytest` completo en Linux: 2394 pasan, 1 se salta y 1 falla, `test_el_zip_no_depende_del_sistema`. Falla igual en `main` en este contenedor, y no toca lo de esta sesión.
- Sigue: ver el CI en verde y fusionar el PR 113 si el equipo está de acuerdo. Después, la 16p.
- Bloqueado: nada. Sin comprobar: el servidor publicado, Windows y archivos reales.
