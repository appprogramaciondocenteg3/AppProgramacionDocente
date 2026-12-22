import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { Observable, map, of, tap } from 'rxjs';
import { Falla, Respuesta } from '../../escenario/interfaces/escenario';
import { responder } from '../../escenario/utils/responder';
import { API_URL } from '../api-url';
import { Sesion } from '../interfaces/sesion';

/**
 * Quién entró, según la API (specs/interfaz-ingreso). La interfaz solo muestra u oculta con esto: la
 * que niega es la API. La cookie es `HttpOnly`, así que no hay nada que guardar en el navegador.
 */
@Injectable({ providedIn: 'root' })
export class SesionService {
  private readonly http = inject(HttpClient);
  private readonly url = `${inject(API_URL)}/sesion`;

  /** `undefined`: todavía no se pregunta. `null`: nadie ha entrado. */
  readonly actual = signal<Sesion | null | undefined>(undefined);
  /** Por qué no se pudo saber quién entró. Lo muestra el ingreso. */
  readonly falla = signal<Falla | null>(null);
  /** La sesión terminó sin que la persona pulsara «Salir»: venció o la cerró un administrador. */
  readonly terminada = signal(false);

  readonly puedeEditar = computed(() => this.actual()?.permisos.editar === true);
  /** La consola y la IA de consultas (16l y 16m). */
  readonly puedeUsarConsultas = computed(() => this.actual()?.permisos.usarConsultas === true);

  /** La sesión de ahora. Solo pregunta si no se sabe. */
  conocer(): Observable<Sesion | null> {
    const actual = this.actual();
    return actual === undefined ? this.preguntar() : of(actual);
  }

  /** Pregunta quién entró. Un 401 es una respuesta: nadie. Con otra falla, no se sabe. */
  preguntar(): Observable<Sesion | null> {
    return responder(this.http.get<unknown>(this.url), esSesion).pipe(
      map((r) => {
        const nadie = !r.ok && r.falla.codigo === 'sin_sesion';
        this.falla.set(r.ok || nadie ? null : r.falla);
        this.actual.set(r.ok ? r.valor : nadie ? null : undefined);
        return r.ok ? r.valor : null;
      }),
    );
  }

  entrar(correo: string, contrasena: string): Observable<Respuesta<Sesion>> {
    return this.guardar(this.http.post<unknown>(this.url, { correo, contrasena }));
  }

  /** Cambia la propia. Cierra las otras sesiones de la cuenta; esta sigue. */
  cambiarContrasena(actual: string, nueva: string): Observable<Respuesta<Sesion>> {
    const cuerpo = { contrasenaActual: actual, contrasenaNueva: nueva };
    return this.guardar(this.http.put<unknown>(`${this.url}/contrasena`, cuerpo));
  }

  /** Cierra la sesión en el servidor. Si falla sigue abierta: la cookie no se borra desde aquí. */
  salir(): Observable<Respuesta<null>> {
    const nada = (cuerpo: unknown): cuerpo is null => cuerpo === null;
    return responder(this.http.delete<unknown>(this.url), nada).pipe(
      tap((r) => {
        if (!r.ok) return;
        this.actual.set(null);
        this.terminada.set(false);
      }),
    );
  }

  /** Un pedido respondió que no hay sesión. */
  terminar(): void {
    this.actual.set(null);
    this.terminada.set(true);
  }

  /** La API avisó que falta cambiar la contraseña. */
  exigirCambio(): void {
    this.actual.update((s) => s && { ...s, debeCambiarContrasena: true });
  }

  private guardar(pedido: Observable<unknown>): Observable<Respuesta<Sesion>> {
    return responder(pedido, esSesion).pipe(
      tap((r) => {
        if (!r.ok) return;
        this.actual.set(r.valor);
        this.falla.set(null);
        this.terminada.set(false);
      }),
    );
  }
}

function esSesion(cuerpo: unknown): cuerpo is Sesion {
  const s = cuerpo as Partial<Sesion> | null;
  return (
    typeof s?.correo === 'string' &&
    typeof s.debeCambiarContrasena === 'boolean' &&
    typeof s.permisos?.editar === 'boolean'
  );
}
