import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, map } from 'rxjs';
import { Respuesta } from '../../escenario/interfaces/escenario';
import { responder } from '../../escenario/utils/responder';
import { API_URL } from '../../shared/api-url';
import { CambioCuenta, Cuenta, CuentaNueva } from '../interfaces/cuenta';

/** Las rutas `/cuentas` de la API, solo para administradores (specs/ingreso). Nunca lanzan. */
@Injectable({ providedIn: 'root' })
export class CuentasService {
  private readonly http = inject(HttpClient);
  private readonly url = `${inject(API_URL)}/cuentas`;

  listar(): Observable<Respuesta<Cuenta[]>> {
    return responder(this.http.get<unknown>(this.url), esLista).pipe(
      map((r) => (r.ok ? { ok: true, valor: r.valor.cuentas } : r)),
    );
  }

  crear(cuenta: CuentaNueva): Observable<Respuesta<Cuenta>> {
    return responder(this.http.post<unknown>(this.url, cuenta), esCuenta);
  }

  cambiar(id: number, cambio: CambioCuenta): Observable<Respuesta<Cuenta>> {
    return responder(this.http.patch<unknown>(`${this.url}/${id}`, cambio), esCuenta);
  }

  /** Cierra las sesiones de la cuenta, que tendrá que elegir otra contraseña al entrar. */
  ponerContrasena(id: number, contrasena: string): Observable<Respuesta<Cuenta>> {
    return responder(
      this.http.put<unknown>(`${this.url}/${id}/contrasena`, { contrasena }),
      esCuenta,
    );
  }
}

function esCuenta(cuerpo: unknown): cuerpo is Cuenta {
  const c = cuerpo as Partial<Cuenta> | null;
  return (
    typeof c?.id === 'number' &&
    typeof c.correo === 'string' &&
    typeof c.activa === 'boolean' &&
    typeof c.debeCambiarContrasena === 'boolean' &&
    (c.tipo === 'administrador' || c.tipo === 'lector')
  );
}

function esLista(cuerpo: unknown): cuerpo is { cuentas: Cuenta[] } {
  const lista = (cuerpo as { cuentas?: unknown } | null)?.cuentas;
  return Array.isArray(lista) && lista.every(esCuenta);
}
