# Progreso

Una entrada por archivo: qué se hizo en una sesión, cómo se verificó y qué sigue. Cada sesión crea el suyo y no toca los de otras, así dos sesiones en paralelo no chocan.

- **Nombre:** `AAAA-MM-DD-<id>.md` para la sesión y `AAAA-MM-DD-<id>-revision.md` para su revisión independiente (`-revision2` si hay otra). Ejemplo: `2026-12-17-RC4.md`. La planificación usa `AAAA-MM-DD-planificacion.md`. Lo que no es de una sesión lleva el nombre de lo que fue (`decisiones-ignacio`, `resumen-semanal`).
- **Primera línea:** la fecha, quién la hizo (el nombre siempre escrito igual; los dos nombres si fue entre dos) y la rama. Desde el 2026-12-23 ahí va siempre el integrante, nunca «Claude Code»: Claude lo pregunta al empezar (`CLAUDE.md`, «Reglas»). Si es una revisión o una planificación, va después, entre paréntesis.
- **Nombres**, escritos siempre así: `Felipe`, `Samuel Astudillo`, `Sofía`. Quien no esté en la lista se agrega aquí la primera vez.
- **En los commits:** la misma persona, en una línea `Integrante: <nombre>` al final del mensaje (`git log --grep "^Integrante: Sofía"`). Las entradas y los commits anteriores al 2026-12-23 que dicen «Claude Code» no se corrigen: quién los hizo no quedó anotado.
- **Breve:** unas 20 líneas. La entrada dice qué se hizo, cómo se verificó y qué sigue. El detalle (funciones, decisiones, hallazgos de la revisión) va en el SPEC y no se copia aquí: se cita.
- **Para qué sirve:** es el registro de la sesión. Lo que otras sesiones necesitan saber no va aquí sino en la ficha, `docs/sesiones/<id>.md` («Qué dejó» y «Para las siguientes»).
- **Las entradas hasta el 2026-12-16** se escribían todas en `docs/PROGRESO.md`. Se separaron aquí sin cambiar su texto, por eso varias son más largas y sus títulos no siguen un solo formato; las sesiones 1 a 12 usan `sesion-<n>` en el nombre. `docs/PROGRESO.md` quedó como índice de esas entradas.

Formato:

```
# AAAA-MM-DD · integrante · rama (qué fue)
Qué carpetas cambian y cuáles no. Dónde está el SPEC.
- Hecho: …
- Verificado: (pruebas que corrieron y su resultado, con las cifras)
- Sigue: …
- Bloqueado: … (o «nada»). Sin comprobar: …
```
