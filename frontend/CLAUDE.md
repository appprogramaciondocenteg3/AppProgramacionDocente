# frontend/

- Angular. Toda la lógica de cálculo vive en el backend: aquí solo se muestra, se filtra y se envían cambios.
- La vista principal conserva la organización de la app actual: barra de cifras arriba, lista lateral (Asignaturas, Profesores, Salas), semana de 7 bloques × 5 días al centro y detalle a la derecha. Modos de la semana: HANDOFF §5.3.
- Números con coma decimal, a través del formato que entrega el backend o de un pipe propio; nunca `toFixed` directo.
- Seguridad: nada de `innerHTML` ni `bypassSecurityTrust*` con datos importados. Usa la interpolación de Angular.
- Probar también en ancho de celular.

El proyecto de Angular todavía no existe: lo crea la Sesión 16a (`docs/HOJA-DE-RUTA.md`), que al cerrar anota aquí los comandos exactos.
