# 2026-12-22 · Felipe (planificación) · claude/brave-bell-nbla9d (el nombre del integrante en cada sesión y cada commit)
Solo documentos. No cambia código.
- Hecho: regla nueva en `CLAUDE.md`: Claude pregunta quién está trabajando al empezar una sesión, una revisión o una planificación, y antes de su primer commit. El nombre va en la primera línea de la entrada de `docs/progreso/` y en una línea `Integrante: <nombre>` al final de cada commit. La lista de nombres y el formato, en `docs/progreso/README.md`; el mensaje de inicio sugerido ya lo trae («Soy `<nombre>`»). Corregidas las dos entradas de planificación de hoy de esta rama, que decían «Claude Code».
- Verificado: `python3 tools/revisar_documentos.py`, todo calza.
- Sigue: que la herramienta de las bitácoras lea esos dos lugares. Las sesiones que ya partieron (13d) no tienen la regla hasta que traigan `main`.
- Bloqueado: nada. Sin comprobar: nada revisa la regla de forma automática; una entrada sin nombre pasaría el CI.
