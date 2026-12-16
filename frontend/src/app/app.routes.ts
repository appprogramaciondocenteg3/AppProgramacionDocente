import { Routes } from '@angular/router';
import { HorarioPage } from './horario/pages/horario-page/horario-page';
import { ImportarPage } from './importar/pages/importar-page/importar-page';

export const routes: Routes = [
  { path: 'importar', component: ImportarPage, title: 'Importar planilla · Programación docente' },
  { path: 'horario', component: HorarioPage, title: 'Horario · Programación docente' },
  { path: '**', redirectTo: 'importar' },
];
