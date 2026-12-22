# 2026-12-22 · Felipe (revisión de la planificación; asignada por reparto del equipo) · claude/stoic-clarke-3yudj3 (PR 89)
Solo documentos. Revisión independiente del plan contra `main` (7ce1de3); las correcciones las pidió el equipo y las hizo el mismo chat que revisó, así que nadie más las ha revisado.
- Hecho:
  - **Orden:** la BD1 espera V-25 (si hay base y qué se quiere consultar). Respaldo ya no depende de la BD1 y queda lista. La BD5 espera también V-15.
  - **V-26** dice qué se puede consultar con cada opción y que el seudónimo obliga a leer el RUT.
  - **A19** queda como propuesta del equipo; C-01, «en revisión». Quién corrige «sin base de datos» está en «Qué sigue».
  - **BD1:** clave del profesor, códigos de malla (`ICI_`, `INF_`) y lo que queda sin tabla. **BD3:** ruta del esquema y tope de tamaño por celda. **BD2, BD5, 16l:** datos inventados, lugar de la llave y de dónde sale el esquema.
- Verificado: `python3 tools/revisar_documentos.py`, todo calza. Las reglas de SQLite de la BD3 se probaron con datos inventados (Python 3.13.18, SQLite 3.55.0).
- Sigue: la 16g y Respaldo; llevarle a Ignacio V-25 y V-26.
- Bloqueado: nada nuevo. Sin comprobar: las columnas de la planilla real, el servidor y el pedido original de Ignacio. Quedan sin corregir, por menores: el aviso que copia la celda (SPEC escenario 8) frente al cierre de la BD2, si A7 limita también lo que guarda el servidor, y los títulos de cierre que faltan en las fichas nuevas.
