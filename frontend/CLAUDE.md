# frontend/

- Angular 22 (versión estable al 2026-12-09). Node admitido según angular.dev/reference/versions: `^22.22.3 || ^24.15.0 || ^26.0.0`; Node 26 sirve, así que no hay `.nvmrc`. Nada se instala globalmente: usa `npx @angular/cli`.
- Toda la lógica de cálculo vive en el backend: aquí solo se muestra, se filtra y se envían cambios.
- La vista principal conserva la organización de la app actual: barra de cifras arriba, lista lateral (Asignaturas, Profesores, Salas), semana de 7 bloques × 5 días al centro y detalle a la derecha. Modos de la semana: R-UI-01.
- Números con coma decimal, a través del formato que entrega el backend o de un pipe propio; nunca `toFixed` directo.
- Seguridad: nada de `innerHTML` ni `bypassSecurityTrust*` con datos importados. Usa la interpolación de Angular.
- Probar también en ancho de celular.

[Actualizar con los comandos exactos al crear el proyecto.]
