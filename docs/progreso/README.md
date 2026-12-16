# Progreso

Una entrada por archivo: qué se hizo en una sesión, cómo se verificó y qué sigue. Cada sesión crea el suyo y no toca los de otras, así dos sesiones en paralelo no chocan.

- **Nombre:** `AAAA-MM-DD-<id>.md` para la sesión y `AAAA-MM-DD-<id>-revision.md` para su revisión independiente (`-revision2` si hay otra). Ejemplo: `2026-12-17-RC4.md`. La planificación usa `AAAA-MM-DD-planificacion.md`.
- **Para qué sirve:** es el registro de la sesión. Lo que otras sesiones necesitan saber no va aquí sino en la ficha, `docs/sesiones/<id>.md` («Qué dejó» y «Para las siguientes»).
- **Las entradas hasta el 2026-12-16** están en `docs/PROGRESO.md`, que ya no se amplía.

Formato:

```
# AAAA-MM-DD · integrante · rama (qué fue)
Qué carpetas cambian y cuáles no. Dónde está el SPEC.
- Hecho: …
- Verificado: (pruebas que corrieron y su resultado, con las cifras)
- Sigue: …
- Bloqueado: … (o «nada»). Sin comprobar: …
```
