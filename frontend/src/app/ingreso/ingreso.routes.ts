import { Routes } from '@angular/router';
import { paraCambiarContrasena, sinSesion } from '../shared/guards/sesion.guard';

export const rutasIngreso: Routes = [
  {
    path: '',
    pathMatch: 'full',
    canActivate: [sinSesion],
    runGuardsAndResolvers: 'always', // si se entra en otra pestaña, esta sigue
    loadComponent: () => import('./pages/ingreso-page/ingreso-page').then((m) => m.IngresoPage),
    title: 'Ingreso · Programación docente',
  },
  {
    path: 'contrasena',
    canActivate: [paraCambiarContrasena],
    runGuardsAndResolvers: 'always',
    loadComponent: () =>
      import('./pages/contrasena-page/contrasena-page').then((m) => m.ContrasenaPage),
    title: 'Cambiar contraseña · Programación docente',
  },
];
