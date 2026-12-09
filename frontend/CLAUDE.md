# frontend/

- Angular 22 (versión estable al 2026-12-09). Node admitido según angular.dev/reference/versions: `^22.22.3 || ^24.15.0 || ^26.0.0`; Node 26 sirve, así que no hay `.nvmrc`. Nada se instala globalmente: usa `npx @angular/cli`.
- Toda la lógica de cálculo vive en el backend: aquí solo se muestra, se filtra y se envían cambios.
- La vista principal conserva la organización de la app actual: barra de cifras arriba, lista lateral (Asignaturas, Profesores, Salas), semana de 7 bloques × 5 días al centro y detalle a la derecha. Modos de la semana: R-UI-01.
- Números con coma decimal, a través del formato que entrega el backend o de un pipe propio; nunca `toFixed` directo.
- Seguridad: nada de `innerHTML` ni `bypassSecurityTrust*` con datos importados. Usa la interpolación de Angular.
- Probar también en ancho de celular.

## Comandos (desde `frontend/`)
- Creado con `npx -y @angular/cli@22 new horarios --directory frontend --skip-git --style=css --ssr=false --routing=false --interactive=false --package-manager=npm`.
- Dependencias: `npm ci` · desarrollo: `npx ng serve` (proxy a `:8000` en `proxy.conf.json`) · pruebas: `npx ng test --watch=false` · compilación: `npx ng build`.
- Desde Claude Code: `.claude/launch.json` tiene las configuraciones `backend` y `frontend` para el navegador integrado.
- Comprobación de seguridad: `grep -rnE 'innerHTML|bypassSecurityTrust|toFixed' src` no debe encontrar nada.

## Estructura
- `core/modelo` (tipos de la API, `formato.ts` copiado de pfFmt_ y tono), `core/puertos` (`EscenariosPuerto`, clase abstracta como token), `infraestructura/http` (su adaptador, conectado solo en `app.config.ts`) y `features/` (`importacion`, `grilla`, `panel-movimiento`, `horario`, `comun`).
- El estado de la pantalla está en `features/horario/horario.store.ts` (señales). Las pruebas usan `PuertoFalso` de `vista-de-prueba.ts`, que la compilación de la app excluye.
