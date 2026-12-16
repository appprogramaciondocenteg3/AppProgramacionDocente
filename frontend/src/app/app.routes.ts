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
  { path: '**', redirectTo: 'importar' },
];
