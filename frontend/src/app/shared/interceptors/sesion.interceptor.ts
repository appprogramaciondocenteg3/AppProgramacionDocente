import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { tap } from 'rxjs';
import { errorDeLaApi } from '../../escenario/utils/falla';
import { API_URL } from '../api-url';
import { SesionService } from '../services/sesion.service';

/**
 * Lo que la API dice de la sesión en cualquier pedido: sin sesión, al ingreso (y después se vuelve a
 * la misma dirección); con la contraseña por cambiar, a cambiarla. La pantalla recibe igual su falla.
 * Entrar, preguntar quién entró y salir no pasan por aquí: ahí un 401 es una respuesta.
 */
export const sesionInterceptor: HttpInterceptorFn = (pedido, seguir) => {
  const api = inject(API_URL);
  if (!pedido.url.startsWith(`${api}/`) || pedido.url === `${api}/sesion`) return seguir(pedido);
  const sesion = inject(SesionService);
  const router = inject(Router);
  const quien = sesion.actual()?.correo;
  return seguir(pedido).pipe(
    tap({
      error: (e: HttpErrorResponse) => {
        // Una respuesta atrasada, de antes de salir o de otra cuenta, no cierra la sesión de ahora.
        const ahora = sesion.actual();
        if (!ahora || ahora.correo !== quien) return;
        // Por el estado y no por el código: al bajar un archivo, el error llega como `Blob`.
        if (e.status === 401) {
          sesion.terminar();
          void router.navigate(['/ingreso'], { queryParams: { volver: router.url } });
        } else if (e.status === 403) {
          const codigo = errorDeLaApi(e)?.codigo;
          if (codigo === 'debe_cambiar_contrasena') {
            sesion.exigirCambio();
            void router.navigate(['/ingreso/contrasena'], { queryParams: { volver: router.url } });
          } else if (codigo === 'sin_permiso') sesion.preguntar().subscribe();
        }
      },
    }),
  );
};
