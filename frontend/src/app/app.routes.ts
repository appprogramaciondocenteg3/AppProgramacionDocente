import { Routes } from '@angular/router';
import { conSesion, paraConsultas, paraCuentas, paraEditar } from './shared/guards/sesion.guard';

/**
 * Todo lo de aquí pide sesión: una pantalla nueva se agrega aquí. Los guards corren también al revisar
 * la misma dirección (`SesionService.revisar`): la cuenta pudo cambiar con la pantalla abierta.
 */
const pantallas: Routes = [
  {
    path: 'importar',
    canActivate: [paraEditar],
    loadComponent: () =>
      import('./importar/pages/importar-page/importar-page').then((m) => m.ImportarPage),
    title: 'Importar planilla · Programación docente',
  },
  {
    path: 'escenarios',
    loadComponent: () =>
      import('./escenarios/pages/escenarios-page/escenarios-page').then((m) => m.EscenariosPage),
    title: 'Escenarios · Programación docente',
  },
  {
    path: 'horario',
    loadComponent: () =>
      import('./horario/pages/horario-page/horario-page').then((m) => m.HorarioPage),
    title: 'Horario · Programación docente',
  },
  {
    path: 'prediccion',
    loadComponent: () =>
      import('./prediccion/pages/prediccion-page/prediccion-page').then((m) => m.PrediccionPage),
    title: 'Predicción · Programación docente',
  },
  {
    path: 'diagnosticos',
    loadComponent: () =>
      import('./diagnosticos/pages/diagnosticos-page/diagnosticos-page').then(
        (m) => m.DiagnosticosPage,
      ),
    title: 'Diagnósticos · Programación docente',
  },
  {
    path: 'profesores',
    loadComponent: () =>
      import('./profesores/pages/profesores-page/profesores-page').then((m) => m.ProfesoresPage),
    title: 'Profesores · Programación docente',
  },
  {
    path: 'consultas',
    canActivate: [paraConsultas],
    loadComponent: () =>
      import('./consultas/pages/consultas-page/consultas-page').then((m) => m.ConsultasPage),
    title: 'Consultas · Programación docente',
  },
  {
    path: 'cuentas',
    canActivate: [paraCuentas],
    loadComponent: () =>
      import('./cuentas/pages/cuentas-page/cuentas-page').then((m) => m.CuentasPage),
    title: 'Cuentas · Programación docente',
  },
  { path: '', pathMatch: 'full', redirectTo: 'inicio' },
  {
    path: 'inicio',
    loadComponent: () => import('./inicio/pages/inicio-page/inicio-page').then((m) => m.InicioPage),
    title: 'Inicio · Programación docente',
  },
];

export const routes: Routes = [
  {
    path: 'ingreso',
    loadChildren: () => import('./ingreso/ingreso.routes').then((m) => m.rutasIngreso),
  },
  {
    path: '',
    canActivateChild: [conSesion],
    children: pantallas.map((p) => ({ ...p, runGuardsAndResolvers: 'always' })),
  },
  { path: '**', redirectTo: 'inicio' },
];
