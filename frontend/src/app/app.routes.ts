import { Routes } from '@angular/router';
import { Importar } from './importar/importar';

export const routes: Routes = [
  { path: 'importar', component: Importar, title: 'Importar planilla · Programación docente' },
  { path: '**', redirectTo: 'importar' },
];
