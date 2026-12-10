# Escenario B (inventado)

Reconstrucción del escenario de HANDOFF §11, cuyo anexo `escenario-prueba-B.json` no se conservó. Todos los datos son inventados: las siglas AAA1001…DDD4004 y los profesores ANA, BETO, CARLA, DANI y EVA no existen.

**Formato:** es la forma de la grilla antigua (la hoja HorariosYSalas, igual que `pfFixture_`), **no** el formato de importación de la versión web, que sigue pendiente (V-01…V-04). Cuando se decida, se agregará aquí la versión en ese formato y una prueba de que ambas dan lo mismo.

## Archivos

- `horario.json`: matriz de 37 filas × 23 columnas.
  - Fila 0: salas y capacidad («S1», «capac: 40»; S2 30; S3 20) en las columnas 3, 8 y 13.
  - Fila 1: encabezados. Cada sala tiene Curso, Actividad, Profesores, Sala y Est. Después vienen Disponibilidad, Disponibilidad Agregados, una columna vacía, sigla y profesor.
  - Filas 2-36: Lu…Vi × bloques 1-2…13-14, en ese orden.
  - Disponibilidad: «A, B, C, D» en todos los bloques. E (EVA) solo en «Disponibilidad Agregados» de Lu 3-4, Ma 5-6 y Vi 1-2.
  - Diccionario sigla → profesor (A ANA … E EVA) en las filas 2-6.
  - 13 clases, todas CATEDRA con Est = 20:

    | Paralelo | Clases | Profesor |
    |---|---|---|
    | AAA1001-1 | Lu 1-2 S1, Mi 1-2 S1 | ANA |
    | AAA1001-2 | Lu 3-4 S1, Mi 3-4 S1 | BETO |
    | BBB2002-1 | Lu 1-2 S2, Ju 5-6 S2 | CARLA |
    | BBB2002-2 | Lu 3-4 S2, Ju 9-10 S2 | DANI |
    | CCC3003-1 | Lu 3-4 S3, Vi 1-2 S3 | EVA |
    | DDD4004-1 | Mi 5-6 S2 | ANA |
    | MAT1000-XX | Ma 1-2 S1, Ju 1-2 S1 | (vacío) |
- `prediccion.json`: forma de PREDICCION (`[alumno, "SIGLA, SIGLA"]`), con 9 alumnos.
- `config.json`: R = 1, semilla 12345, V = 4 y sin listas del semestre. La mejora local depende del caso.

## Qué prueba

Los casos G-01…G-12 de HANDOFF §11: fotografía con y sin mejora local, ventanas, choques, resumen, FO, sugerencias con y sin reubicar, verificación completa, combinaciones y salas libres. Los resultados exactos del código antiguo están en `tools/paridad/esperados/`. Por ejemplo, la fotografía con mejora local (G-04) es:

```
PF1;2;9;AAA1001-01,BBB2002-02,CCC3003-01,AAA1001-02,BBB2002-01,MAT1000-XX,DDD4004-01
0001,020304,0200,0204,0503,050001,02,0304,0603
```
