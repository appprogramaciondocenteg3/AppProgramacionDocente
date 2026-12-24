import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { tap } from 'rxjs';
import { API_URL } from '../../shared/api-url';
import { EscenarioService } from '../services/escenario.service';
import { conCuerpoLeido, errorDeLaApi } from '../utils/falla';

/**
 * El escenario que se está viendo ya no existe, porque alguien lo borró: se olvida y se lleva a la
 * lista (specs/interfaz-escenarios, sección 6). Vale para cualquier pedido bajo `/escenarios/{id}`,
 * también el de un archivo. Una respuesta atrasada de otro escenario no saca a nadie de donde está.
 */
export const escenarioInterceptor: HttpInterceptorFn = (pedido, seguir) => {
  const base = `${inject(API_URL)}/escenarios/`;
  if (!pedido.url.startsWith(base)) return seguir(pedido);
  const id = decodeURIComponent(pedido.url.slice(base.length).split('/')[0]);
  const servicio = inject(EscenarioService);
  const router = inject(Router);

  const llevarALaLista = (e: HttpErrorResponse) => {
    if (errorDeLaApi(e)?.codigo !== 'escenario_no_encontrado') return;
    const direccion = router.parseUrl(router.url);
    const ruta = router.url.split(/[?#]/)[0];
    // Inicio, sin escenario en la dirección, muestra el último. La lista lo dice junto a su escenario.
    const visto =
      direccion.queryParams['escenario'] ?? (ruta === '/inicio' ? servicio.ultimo() : undefined);
    servicio.olvidar(id);
    if (visto !== id || ruta === '/escenarios') return;
    servicio.noEncontrado.set(true);
    void router.navigateByUrl('/escenarios', { replaceUrl: true });
  };

  return seguir(pedido).pipe(
    tap({
      error: (e: HttpErrorResponse) => {
        if (e.status === 404) void conCuerpoLeido(e).then(llevarALaLista);
      },
    }),
  );
};
