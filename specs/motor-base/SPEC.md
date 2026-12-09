# SPEC — motor-base: configuración, formato de cifras y generador con semilla

## Encargo
- Funcionalidad y responsable: base del motor Python (`backend/motor/`). Sesión 3, equipo con Claude Code.
- Tarjeta del tablero: Sesión 3 — esqueleto del backend y primeras funciones del motor.
- Usuario, situación concreta y decisión que necesita tomar: ninguna directa. Son piezas que usan todas las funcionalidades siguientes. La fotografía necesita el generador con semilla (R-FOT-01). Toda cifra que ve el usuario pasa por `pfFmt_`. Cada cálculo parte de la configuración por defecto.
- Estado: entregado (Sesión 3, 2026-12-09), en revisión en el PR #4. No requiere revisión de Ignacio: solo reproduce comportamiento observado.
- Fecha y resultado de la revisión: 2026-12-09. El equipo decidió el destino de `pfRandom_` (ver «Funciones antiguas que cubre»).

## Comportamiento actual y cambio solicitado
Se conserva el comportamiento de `legacy/apps-script-2026-12-07/PF_Todo.gs` sin cambios. No se propone ningún cambio de reglas.

Ejemplo observado (G-03, `tools/paridad/esperados/G-03.json`): `pfFmt_(2.35)` muestra «2,4», `pfFmt_(-2.35)` muestra «-2,4», `pfFmt_(0.04)` muestra «≈0» y `pfFmt_(1234567.25)` muestra «1.234.567,3».

Fuera de esta entrega:
- La parte de paralelos de G-03 (`pfNormalizarParalelo_`, `pfCursoDesdeParalelo_`, `pfNormalizarCurso_`), que es del catálogo.
- `mulberry32_` de `Prediccion.gs` (l. 839). Es otra función y no tiene prueba G-xx.
- La API (solo `/salud`), la importación y el despliegue.

## Datos e interfaces
Todo es lógica pura en `backend/motor/`, sin E/S. Las pruebas leen los JSON; el motor no.

| Módulo | Función Python | Entrada → salida |
|---|---|---|
| `motor/azar.py` | `mulberry32(semilla) -> Callable[[], float]` | semilla (se reduce a uint32 como `>>> 0`) → generador de flotantes en [0, 1) |
| `motor/formato.py` | `fmt(x) -> str` | número (o `None`, `bool`, texto numérico) → texto con coma decimal y punto de miles |
| `motor/formato.py` | `miles(n) -> str` | texto o número → texto con punto cada 3 cifras |
| `motor/formato.py` | `redondear_js(x: float) -> float` | auxiliar: `Math.round` de JS |
| `motor/formato.py` | `texto_js(x) -> str` | auxiliar: `String(número)` de JS |
| `motor/config.py` | `config_por_defecto() -> dict` | → dict nuevo con las mismas claves (camelCase), valores y orden que el original |

Ejemplo (datos inventados): `r = mulberry32(12345)`; `r()` da 0.9797282677609473. `fmt(27000 / 20)` da «1.350».

## Funciones antiguas que cubre

| Función | Origen | Destino | HANDOFF | Fila de INVENTARIO |
|---|---|---|---|---|
| `pfConfigPorDefecto` | PF_Todo.gs:40 | `backend/motor/config.py` | §7.4 (la fila cita §4.1–4.2, §5.1–5.2) | PF_Indice, línea 38 |
| `pfFmt_` | PF_Todo.gs:109 | `backend/motor/formato.py` | §5.6.3 | PF_Indice, línea 39 |
| `pfMiles_` | PF_Todo.gs:120 | `backend/motor/formato.py` | §5.6.3 | PF_Indice, línea 40 |
| `pfRandom_` | PF_Todo.gs:144 | `backend/motor/azar.py` (el inventario decía `fotografia.py`) | §5.1, §5.6.2 | PF_Indice, línea 43 |

**Decisión del equipo (2026-12-09, Sesión 3) sobre `pfRandom_`:** va en un módulo propio, `motor/azar.py`. El generador no es solo de la fotografía. Lo usan la fotografía (un generador para toda la corrida), cada movimiento con reubicación (uno nuevo cada vez) y la verificación completa (uno por simulación), según HANDOFF §5.6.2. Con un módulo propio, `movimiento.py` no tiene que importar `fotografia.py` solo por el generador. Se actualizan la fila del INVENTARIO y la tabla de módulos de `docs/ARQUITECTURA.md`. `pfBarajar_` (l. 155) sigue en `catalogo.py` por ahora. Su destino natural también sería `azar.py`, pero se decide cuando se porte.

## Reglas y decisiones abiertas

Estados: [OBS] comportamiento observado en el código antiguo · [PROP] propuesta del equipo · [CONF] decisión confirmada por Ignacio.

### Generador (`pfRandom_` → `mulberry32`)
- **R-FOT-01** [OBS] Es determinista: la misma semilla (12345 por defecto) da la misma secuencia. Obligatoria.
- [OBS] Algoritmo exacto de HANDOFF §5.1. Todo en enteros sin signo de 32 bits: la semilla pasa por `>>> 0`, el estado suma `0x6D2B79F5` módulo 2³², y `Math.imul` toma los 32 bits bajos del producto. Devuelve `uint32 / 4294967296`. En Python se usan máscaras `& 0xFFFFFFFF`. Paridad exacta (`==`).
- [OBS] La semilla pasa por `>>> 0` (ToUint32 de JS) y se reproduce completo. Primero se aplica `Number()`: los enteros mayores que 2^53 se redondean a flotante, `"12345"` vale 12345 y `true` vale 1. Después se quitan los decimales hacia 0 (`1.5` → 1, `-1.5` → -1) y se reduce módulo 2³² (`-1 >>> 0` = 4294967295). NaN, `null`, ±Infinity y el texto no numérico dan 0.
  - **Cambio tras la segunda mirada (2026-12-09):** la primera versión rechazaba las semillas que no eran `int` [PROP]. Una configuración leída de JSON o XLSX puede traer `12345.0`, y el motor antiguo funcionaba con ella. Además, las semillas mayores que 2^53 daban otra secuencia, porque se aplicaba la máscara al entero exacto.
- [OBS] §5.6.2: quién crea generadores y cuántos. Lo aplicará quien porte la fotografía y los movimientos.

### Formato (`pfFmt_`, `pfMiles_`)
- [OBS] `Number(x) || 0`: `null`, `NaN`, `false` y el texto no numérico valen 0 y se muestran como «0». En Python se convierten `None`, `bool`, `str` y cualquier `numbers.Real` (también numpy). El texto sigue las reglas de `Number()`: espacios recortados, vacío = 0, decimal o exponencial, `Infinity`, `0x…`. Un entero que no cabe en un flotante vale ±Infinity, igual que en JS.
- [PROP] Otro tipo (`Decimal`, listas, fechas…) lanza `TypeError` en vez de valer 0 en silencio. Así un error de la importación se ve, en lugar de mostrar «0». En JS, `Number(objeto)` daría NaN y se vería «0»; con los datos del código antiguo esto no ocurre.
- [OBS] Cero exacto → «0». Distinto de cero, pero que redondea a 0,0 → «≈0» («casi nada» no es «nada»).
- [OBS] Redondeo simétrico a un decimal: `signo · Math.round(|x|·10) / 10`. Así -2,35 se ve «-2,4» igual que 2,35 se ve «2,4».
- [OBS] **`Math.round` de JS:** entero más cercano y, en el empate, hacia +∞. Se implementa como `f = floor(x)`, `f + 1 si x − f ≥ 0,5 si no f`. **Diferencia con HANDOFF §5.6.3:** el HANDOFF sugería `floor(x + 0.5)`, que falla en `0.49999999999999994` (`Math.round` da 0, pero `floor(x + 0.5)` da 1, porque la suma redondea a 1,0). Comprobado en Node el 2026-12-09. No cambia ningún resultado de G-xx. Manda el código; §5.6.3 se corrigió en esta misma sesión.
- [OBS] El texto del número es `String()` de JS: «2» y no «2.0», «1e+21» y no «1e21». Desde 1e21, `String()` usa notación exponencial y `pfFmt_` devuelve, por ejemplo, «1e+21» sin puntos de miles. Se reproduce. Ninguna cifra real del horario llega a ese tamaño.
- [OBS] `pfMiles_` aplica la expresión `\B(?=(\d{3})+(?!\d))` a todo el texto. Con decimales también pone puntos tras la coma (`pfMiles_(1234.5678)` da «1.234.5.678»). `pfFmt_` nunca le pasa decimales; se reproduce tal cual. En Python se usa `re.ASCII` para que `\d` y `\B` coincidan con los de JS.
- [OBS] Las cifras de alumnos se dividen por las réplicas antes de formatear (CLAUDE.md, R-FOT-04). Eso lo hace quien llama, no `fmt`.

### Configuración (`pfConfigPorDefecto`)
- [OBS] HANDOFF §7.4. Son 31 claves en el orden del original. Las claves y los valores son los mismos, también las de hojas y columnas de Sheets (`hojaHorarios`, `columnaClaveAsignaturas`…). Se conservan mientras se porta. Cuáles sobran en la web se decide con la importación (V-01…V-03).
- [OBS] Cada llamada devuelve un objeto nuevo: el código antiguo modifica la configuración que recibe (`cfg.semilla = 1`, `cfg.bloquesProtegidos = []`, PF_Todo.gs l. 5928, 6269). En Python, las listas y los diccionarios interiores tampoco se comparten entre llamadas.
- [PROP] Se usa un `dict` con las claves en camelCase, igual que JS, y no una dataclass. Así los JSON de `tools/paridad/` y la API se pueden traducir clave a clave. Las dataclasses quedan para las entidades de HANDOFF §4.2.
- [OBS] `docs/ARQUITECTURA.md` cita §4.6 para `config.py`, pero la tabla de valores está en §7.4. Se corrige la referencia.

### Preguntas para Ignacio
Ninguna. Esta entrega no toca reglas de negocio con decisiones abiertas.

## Criterios de aceptación
1. Dada la semilla 12345, cuando se piden tres valores a `mulberry32`, entonces son exactamente `0.9797282677609473, 0.3067522644996643, 0.484205421525985` (G-01, comparación `==`).
2. Dada una semilla negativa, mayor que 2³² o 2^53, no entera, de texto, `None`, booleana o no finita, cuando se generan valores, entonces coinciden con los que da `pfRandom_` en Node para la misma semilla.
3. Dados los números de G-03 (`2.35, -2.35, 0.04, 25700.5, 1234567.25`), cuando se formatean, entonces el texto es igual al de `G-03.json › resultado.fmt`.
4. Dados los asertos de `runTestsPF` (PF_Todo.gs l. 5877-5894), cuando se formatea `40/20`, `48/20`, `-47/20`, `1/40`, `0`, `27000/20`, `23318/20`, `-1234.5`, `999.94`, `pfMiles_(25700)` y `pfMiles_(128)`, entonces se obtiene «2», «2,4», «-2,4», «≈0», «0», «1.350», «1.165,9», «-1.234,5», «999,9», «25.700» y «128».
5. Caso límite: dado `-2.5`, cuando se redondea, entonces da -2, y `0.49999999999999994` da 0 (como `Math.round`). Dado `None`, `"abc"` o `NaN`, `fmt` devuelve «0». Dado `1e21`, devuelve «1e+21». Dado `10**400`, devuelve «Infinity» sin caerse. Dado un `Decimal`, lanza `TypeError`.
6. Dada la configuración por defecto, cuando se compara con `pfConfigPorDefecto()` ejecutado en Node, entonces las claves, su orden y los valores son iguales. Si se modifica una lista de la configuración devuelta, la siguiente llamada no cambia.
7. `motor/` no importa `fastapi`, `json`, `pathlib`, `os` ni `io`.

## Verificación de punta a punta
- `cd backend && pytest`: pasan G-01, la parte `fmt` de G-03, los asertos portados de `runTestsPF` y las comparaciones en vivo con Node. Sin `node`, esas pruebas fallan; para omitirlas a propósito hay que definir `PARIDAD_SIN_NODE=1`.
- Las pruebas en vivo usan `tools/paridad/cargar-legacy.js`, que ejecuta `PF_Todo.gs` sin modificarlo, con las mismas entradas que el motor Python.
- `uvicorn app.main:app` y `GET /salud` responde `{"estado": "ok"}`.

## Entrega
- 2026-12-09, Sesión 3: `cd backend && .venv/Scripts/python -m pytest` dio 69 pruebas en verde y ninguna omitida. Se cumplen los criterios 1 a 7: G-01, G-03 `fmt`, runTestsPF, comparación en vivo con Node, configuración, motor sin E/S. `GET /salud` responde 200.
- Diferencias pendientes: ninguna con el código antiguo. El texto de HANDOFF §5.6.3 (`floor(x + 0.5)`) ya está corregido.
- Segunda mirada (2026-12-09, sesión nueva, solo lectura): sin diferencias en unas 104 000 entradas de `fmt`, `miles` y `texto_js` comparadas con Node. Encontró 5 problemas, corregidos en la misma rama:
  1. Los enteros enormes hacían caer `fmt`, `miles` y `texto_js`.
  2. Las semillas mayores que 2^53 daban otra secuencia.
  3. Se rechazaban las semillas que no eran enteros.
  4. Sin Node, las comparaciones en vivo se omitían en silencio.
  5. Los tipos no previstos valían 0 sin avisar.
  Resultado tras corregirlos: 90 pruebas en verde con Node. Sin Node dan error; con `PARIDAD_SIN_NODE=1` se omiten 31.
