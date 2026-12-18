# RC3 · Ventanas corregidas

- **Tipo:** Regla confirmada (V-23). **Módulo:** `metricas/`.
- **Depende de:** nada.
- **Lee antes:** HANDOFF R-MET-01, 02 y 06, B-06 y V-23; specs/metricas (preguntas 1 y 2).

## Encargo

- **Alcance:** validar que la ventana ideal sea al menos 1. Las clases en el mismo bloque cuentan como choque y no como ventana (el traslape deja de sumar 7).
- **Decide el SPEC:** cómo llega el modo corregido a la mejora local de la fotografía, al resumen y a la FO, que usan las ventanas.
- **Cierre:** casos a mano; G-02 y G-08 sin cambios.

## Qué dejó

- `backend/motor/metricas/modo.py` (nuevo): el modo de las ventanas viaja en `config["modoVentanas"]` (`"antiguo"` o `"v23"`; ausente = antiguo, fuera de `config_por_defecto()`). `modo_ventanas_de_config(config)` lo lee y, en v23, valida la ventana ideal; `validar_ventana_ideal` lanza `VentanaIdealInvalida` (un `ValueError`) si no es un número finito ≥ 1 (decimales sí [PROP]; texto y `bool` no).
- En v23 el traslape suma 0 ventanas (sigue siendo choque) y la ventana ideal no se reemplaza por 4. Llevan `modo_ventanas=` (por palabra clave, antiguo por defecto): `ventana_cruda`, `ventana`, `ventana_dia`, `ventana_de_conteos`, `umbral_ventana`, `metricas_alumno`, `estado_desde_fotografia`, `fotografia.busqueda_local` y `diagnosticos.combinaciones`. `razones`, la fotografía, los cambios, los movimientos y el reparto lo leen de su configuración; el resumen lo hereda del `estado`; las dos huellas de vigencia suman `"v23"`. Tabla completa en specs/ventanas-corregidas, «Cómo llega el modo a cada parte».
- La mejora local decide igual en los dos modos (los traslapes no cambian con ningún cambio que prueba): la fotografía no cambia; solo las cifras. Con bloques válidos, cruda v23 = cruda antigua − 7 × choques.
- Verificado: casos a mano del SPEC y 70 pruebas en `backend/tests/test_ventanas_v23.py`, incluida una que exige que todo llamado del motor a esas funciones pase `modo_ventanas=` (`CON_MODO_VENTANAS`). Suite completa: 1829 pasan, 1 se salta; G-02, G-04 a G-08 y el resto sin cambios. No toca `backend/app/` ni `frontend/`.

## Para las siguientes

- **Para la 13e2 y la 13f** (la primera que toque `backend/app/escenarios/`, o la que decida la planificación): la API todavía calcula todo en el modo antiguo. Para encender V-23: agregar `"modoVentanas": "v23"` a la configuración del escenario (junto a `modoNormalizacion`, en `servicio.py`), pasar `modo_ventanas=modo_ventanas_de_config(config)` en `modelo.py` (`estado_desde_fotografia`) y en las dos llamadas a `motor.combinaciones` de `diagnosticos.py`, y responder `VentanaIdealInvalida` como error de datos (422) si la ventana ideal llega a ser editable. Lo demás (fotografía, cambios, movimientos, reparto, huellas) ya lo lee de la configuración. Cambiar de modo cambia las huellas: pide regenerar.
- **Para la 15:** en v23 la FO no ve los choques (antes el 7 del traslape era su único castigo): specs/ventanas-corregidas, pregunta 2.

## Preguntas que deja

- specs/ventanas-corregidas, pregunta 1 (Ignacio): ¿la ventana ideal puede ser decimal? Hoy se acepta [PROP]. No frena.
- specs/ventanas-corregidas, pregunta 2 (Ignacio y el equipo, con V-12): en v23 la FO no castiga los choques; ¿se agrega un término o se acepta? No frena; pesa en la decisión de la 15.
