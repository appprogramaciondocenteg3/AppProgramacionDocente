import { Routes } from '@angular/router';
import { Horario } from './horario/horario';
import { Importar } from './importar/importar';

export const routes: Routes = [
  { path: 'importar', component: Importar, title: 'Importar planilla · Programación docente' },
  { path: 'horario', component: Horario, title: 'Horario · Programación docente' },
  { path: '**', redirectTo: 'importar' },
];
