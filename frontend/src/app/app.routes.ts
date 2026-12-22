import { Routes } from '@angular/router';

export const routes: Routes = [
  {
    path: 'importar',
    loadComponent: () =>
      import('./importar/pages/importar-page/importar-page').then((m) => m.ImportarPage),
    title: 'Importar planilla · Programación docente',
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
  { path: '', pathMatch: 'full', redirectTo: 'inicio' },
  {
    path: 'inicio',
    loadComponent: () => import('./inicio/pages/inicio-page/inicio-page').then((m) => m.InicioPage),
    title: 'Inicio · Programación docente',
  },
  { path: '**', redirectTo: 'importar' },
];
