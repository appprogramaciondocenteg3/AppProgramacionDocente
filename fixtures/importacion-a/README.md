# importacion-a — planilla inventada para la importación (Sesión 13a)

`planilla.xlsx` es una planilla **inventada** con la forma de la real (HANDOFF §7.1): siglas, nombres, salas, correos y alumnos no existen. La genera `generar.py` (reproducible: el archivo sale idéntico cada vez):

```
backend/.venv/Scripts/python fixtures/importacion-a/generar.py
```

Prueba: `backend/tests/test_importacion.py` (y `test_importacion_api.py`). SPEC: `specs/importacion/SPEC.md`.

## Qué trae
- **HorariosYSalas:** 35 bloques más una fila repetida (fila 38). Salas: IBC 2-C (capac. 40), IBC 2-B (réplica de IBC 2-C, la de la configuración por defecto), LAB 1 (sin capacidad) y una del pool («Tipo Sala»). Columnas `Disponibilidad`, `Disponibilidad Agregados`, `sigla` y `profesor` (A ANA PEREZ, B BRUNO DIAZ, C CARLA ROJAS, D DANIEL SOTO, E EVA LUNA).
- **CursosYProfes, Asignaturas2027-1** (y una Asignaturas2026-2 más vieja, que no se elige), **MALLAS, ALUMNOS** (con una columna `rut` inventada que no se lee), **DIRECTORIO, ProfesoresPorActividad, AprobacionAnterior** (componente G).
- **PREDICCION** y **Tabla horarios**: no se importan (V-04, V-18).

## Informe esperado (orden del informe)

| Nivel | Código | Hoja | Celda | Caso (fila de HANDOFF §9.1 o regla) |
|---|---|---|---|---|
| salto_fila | fecha_en_celda | MALLAS | E8 | Semestre convertido en fecha |
| salto_fila | tipo_invalido | MALLAS | C9 | «cuatro» en `Cr.` |
| salto_fila | fecha_en_celda | ALUMNOS | F5 | Fecha en `opt_faltantes` |
| salto_fila | tipo_invalido | Asignaturas2027-1 | D5 | **Caso límite:** el semestre dice «ANA PEREZ» |
| salto_fila | paralelo_invalido | CursosYProfes | D13 | `FIN100-1401` (B-01) |
| salto_fila | fecha_en_celda | CursosYProfes | D14 | Fecha en `Paralelo` |
| salto_clase | paralelo_invalido | HorariosYSalas | D4 | `FIN100-1401` (B-01, V-09) |
| salto_fila | fecha_en_celda | HorariosYSalas | C5 | «5-6» convertido en fecha (B-22): toda la fila |
| salto_clase | actividad_desconocida | HorariosYSalas | E6 | «Cátedra» |
| salto_fila | bloque_invalido | HorariosYSalas | A7 | «LU 9 - 10» (día en mayúsculas) |
| salto_fila | bloque_invalido | HorariosYSalas | C8 | «constructor» en Bloque (palabra de JS) |
| salto_clase | fecha_en_celda | HorariosYSalas | D10 | Fecha en Curso |
| salto_clase | tipo_invalido | HorariosYSalas | P10 | Número en Profesores |
| advertencia | fecha_en_celda | HorariosYSalas | X20 | Fecha en Disponibilidad: la celda queda vacía |
| advertencia | bloque_repetido | HorariosYSalas | C38 | Ma 3 - 4 otra vez |
| salto_clase | sala_doble | HorariosYSalas | D38 | Dos clases en IBC 2-C en Ma 3 - 4 |
| advertencia | bloque_faltante | HorariosYSalas | — | Lu 5 - 6, Lu 9 - 10, Lu 11 - 12 (sus filas se saltaron) |
| advertencia | sala_sin_capacidad | HorariosYSalas | N1 | LAB 1 (B-09) |
| advertencia | servicio_mezclado | HorariosYSalas | D12 | `MAT1002-01` y `MAT1002-X` (I3) |
| advertencia | profesor_sin_sigla | HorariosYSalas | P11 | FANTASMA GOMEZ (B-10) |
| advertencia | choque_profesor | HorariosYSalas | P13 | ANA PEREZ en AAA1001-02 y BBB2002-01 (V-07) |
| advertencia | paralelo_sin_profesor | HorariosYSalas | F15 | DDD4004-01 (B-11) |
| advertencia | fuera_de_listas | HorariosYSalas | N11 | ZZZ9999 no está en Asignaturas2027-1 |
| advertencia | fuera_de_listas | HorariosYSalas | D17 | AAA1001-03 no está en CursosYProfes |
| salto_fila | dato_faltante | DIRECTORIO | A4 | Fila sin nombre |
| salto_fila | actividad_desconocida | ProfesoresPorActividad | B3 | «Lab» |
| advertencia | paralelo_sin_clases | ProfesoresPorActividad | A4 | GGG6006-01 no tiene clases |
| salto_fila | tipo_invalido | AprobacionAnterior | B5 | Aprobación 1,5 |

Sin aviso, a propósito: el laboratorio dividido de CCC3003-01 (fila 14, B-07), la ayudantía «(ANA PEREZ)» (fila 16), `ABC12` y `CLAVE PROTEGIDA` (fila 18, B-04) y la reserva «RESERVADO DECANATO» (fila 12, V-21: cuenta en el resumen).

## Lectura `"v09"` esperada
`FIN100-14-01` → asignatura `FIN100-14`; `IER010-100` → asignatura `IER010`; `MAT1002-X` → `MAT1002-01` de servicio (y por eso también la clase escrita `MAT1002-01`). Resumen: 32 bloques, 4 salas, 18 clases cargadas (5 saltadas), 11 paralelos, 9 asignaturas, 1 id de servicio, 1 reserva.

## Componente G
`AAA1001` y su homologación `XAA1001` (0,5 y 0,7) dan `prob_aprob` 0,6; `BBB2002` pasa de 0,7 a 0,9. `Paralelos 2026` de Asignaturas2027-1: AAA1001 → 3, BBB2002 → 2 (los demás sin dato).

Una consecuencia del código antiguo que se conserva [OBS]: DDD4004 se salta en Asignaturas2027-1 (caso límite) y vuelve a la lista desde CursosYProfes como curso de otra escuela («OTRAS ESCUELAS»), como hace `pfSumarCursosFueraDeLista_`.
