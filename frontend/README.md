# frontend/ — interfaz de la app de horarios

Angular 22 con componentes standalone y señales. Toda la lógica de cálculo vive en el backend:
aquí solo se muestra, se filtra y se envían cambios.

## Comandos (desde `frontend/`)
- Instalar dependencias: `npm ci`
- Servidor de desarrollo: `npx ng serve` (o `npm start`) → http://localhost:4200. El proxy
  (`proxy.conf.json`) envía `/escenarios` y `/salud` al backend en http://localhost:8000.
- Pruebas: `npx ng test --watch=false`
- Compilación: `npx ng build` → `dist/horarios/`

## Carpetas
- `src/app/core/modelo/`: tipos de la API y formato de cifras y colores (copiado de legacy/).
- `src/app/core/puertos/`: `EscenariosPuerto`, la clase abstracta que usa la interfaz.
- `src/app/infraestructura/http/`: su implementación con `HttpClient`.
- `src/app/features/`: `importacion`, `grilla` (la semana), `panel-movimiento` (detalle), `horario`
  (estado con señales, cifras, filtros e informe) y `comun` (pipes de formato).
