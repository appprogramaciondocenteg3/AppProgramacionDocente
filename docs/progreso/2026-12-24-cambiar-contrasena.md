# 2026-12-24 · Samuel Astudillo · arreglo-cambiar-contrasena (arreglo en «Cambiar la contraseña»)
Con Claude Code. Cambia `frontend/` y documentos; `backend/`, `legacy/` y `tools/` no. Detalle en `specs/interfaz-ingreso/SPEC.md`, «Arreglo posterior».
- Hecho: si otra cuenta entra desde otra pestaña, el formulario se crea de nuevo. Las contraseñas de la persona anterior ya no quedan en los campos ni vuelven con «Rehacer». Lo encontró la revisión de la 16m.
- Verificado: `npm test`, 705 pasan (antes, 701), con cuatro pruebas nuevas, tres de las cuales fallan sin el arreglo; `npm run build` sin avisos; prettier; `python3 tools/revisar_documentos.py`; el recorrido en Chrome con dos cuentas en dos pestañas, sin el arreglo, solo vaciando y con el arreglo.
- Sigue: nada. El ingreso se revisó y no se cambia (decisión de Samuel Astudillo): solo conserva lo escrito sin enviar si otra persona entra y sale antes de que la pestaña lo sepa.
- Bloqueado: nada. Sin comprobar: Safari, Firefox y el servidor publicado.
