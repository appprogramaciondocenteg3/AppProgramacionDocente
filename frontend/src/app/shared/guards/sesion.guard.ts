import { inject } from '@angular/core';
import { CanActivateFn, Router, RouterStateSnapshot } from '@angular/router';
import { map } from 'rxjs';
import { rutaInterna } from '../utils/volver';
import { SesionService } from '../services/sesion.service';

const alIngreso = (router: Router, { url }: RouterStateSnapshot, ruta = '/ingreso') =>
  router.createUrlTree([ruta], url === '/' ? {} : { queryParams: { volver: url } });

/** Las pantallas de la app: con sesión y con la contraseña ya cambiada. */
export const conSesion: CanActivateFn = (_, estado) => {
  const router = inject(Router);
  return inject(SesionService)
    .conocer()
    .pipe(
      map((s) => {
        if (!s) return alIngreso(router, estado);
        return s.debeCambiarContrasena ? alIngreso(router, estado, '/ingreso/contrasena') : true;
      }),
    );
};

/** Una pantalla que solo sirve para cambiar algo. Va después de `conSesion`. */
export const paraEditar: CanActivateFn = () =>
  inject(SesionService).puedeEditar() || inject(Router).createUrlTree(['/inicio']);

/** La pestaña Cuentas. Va después de `conSesion`. */
export const paraCuentas: CanActivateFn = () =>
  inject(SesionService).puedeAdministrarCuentas() || inject(Router).createUrlTree(['/inicio']);

/** La pantalla Consultas. Va después de `conSesion`. */
export const paraConsultas: CanActivateFn = () =>
  inject(SesionService).puedeUsarConsultas() || inject(Router).createUrlTree(['/inicio']);

/** El ingreso: quien ya entró sigue a donde iba. */
export const sinSesion: CanActivateFn = (ruta) => {
  const router = inject(Router);
  return inject(SesionService)
    .conocer()
    .pipe(map((s) => !s || router.parseUrl(rutaInterna(ruta.queryParamMap.get('volver')))));
};

/** El cambio de la propia contraseña: con sesión, aunque falte cambiarla. */
export const paraCambiarContrasena: CanActivateFn = (_, estado) => {
  const router = inject(Router);
  return inject(SesionService)
    .conocer()
    .pipe(map((s) => !!s || alIngreso(router, estado)));
};
