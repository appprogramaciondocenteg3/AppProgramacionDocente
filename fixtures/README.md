# fixtures/ — datos inventados

Solo datos inventados. Nunca copias ni extractos de la planilla real, de ALUMNOS ni de PREDICCION, aunque estén anonimizados: este repositorio y GitHub Pages son públicos.

Cada escenario va en su carpeta, con un README corto que diga qué caso prueba y qué resultado se espera. `escenario-b/` tiene la forma de la grilla antigua, en JSON, y es la base de las pruebas de paridad. `importacion-a/` es el caso de prueba de la importación (Sesión 13a): un XLSX inventado con la forma de la planilla, con un caso de cada error de HANDOFF §9.1 y su informe esperado en el README; se regenera con `generar.py`. La copia anonimizada de la planilla real no va aquí (V-02): su prueba corre solo en local (`IMPORTACION_COPIA_REAL`, ver `backend/CLAUDE.md`).
