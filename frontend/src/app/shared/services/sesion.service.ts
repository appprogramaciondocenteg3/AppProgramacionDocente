import { HttpClient } from '@angular/common/http';
import { DestroyRef, Injectable, computed, inject, signal } from '@angular/core';
import { Router } from '@angular/router';
import { Observable, Subscription, map, of, tap } from 'rxjs';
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
  private readonly router = inject(Router);
  private readonly alDestruir = inject(DestroyRef);
  private readonly url = `${inject(API_URL)}/sesion`;
  /** Las otras pestañas de la app: comparten la cookie, así que también cambiaron de sesión. */
  private pestanas?: BroadcastChannel;
  private revision?: Subscription;

  /** `undefined`: todavía no se pregunta. `null`: nadie ha entrado. */
  readonly actual = signal<Sesion | null | undefined>(undefined);
  /** Por qué no se pudo saber quién entró. Lo muestra el ingreso. */
  readonly falla = signal<Falla | null>(null);
  /** La sesión terminó sin que la persona pulsara «Salir»: venció o la cerró un administrador. */
  readonly terminada = signal(false);

  readonly puedeEditar = computed(() => this.actual()?.permisos.editar === true);
  /** La consola y la IA de consultas (16l y 16m). */
  readonly puedeUsarConsultas = computed(() => this.actual()?.permisos.usarConsultas === true);

  /** La pestaña Cuentas (16o). */
  readonly puedeAdministrarCuentas = computed(
    () => this.actual()?.permisos.administrarCuentas === true,
  );

  /** La sesión de ahora. Solo pregunta si no se sabe. */
  conocer(): Observable<Sesion | null> {
    const actual = this.actual();
    return actual === undefined ? this.preguntar() : of(actual);
  }

  /**
   * Pregunta quién entró. Un 401 es una respuesta: nadie. Con otra falla, no se sabe, y sigue la que
   * había. Si mientras tanto se entró o se salió, la respuesta es de antes y no cuenta.
   */
  preguntar(): Observable<Sesion | null> {
    return this.leer().pipe(map(() => this.actual() ?? null));
  }

  /** Si la respuesta vale: si no, ya se entró o se salió por otro lado. */
  private leer(): Observable<boolean> {
    const antes = this.actual();
    return responder(this.http.get<unknown>(this.url), esSesion).pipe(
      map((r) => {
        if (this.actual() !== antes) return false;
        const nadie = !r.ok && r.falla.codigo === 'sin_sesion';
        if (r.ok || nadie) {
          this.falla.set(null);
          this.actual.set(r.ok ? r.valor : null);
        } else if (!antes) this.falla.set(r.falla);
        return true;
      }),
    );
  }

  /**
   * La cuenta pudo cambiar con la pantalla abierta: pregunta y, si cambió, los guards revisan de nuevo
   * la dirección en la que se está.
   */
  revisar(): void {
    const antes = this.actual();
    this.revision?.unsubscribe(); // con dos avisos seguidos, vale la última respuesta
    this.revision = this.leer().subscribe((vale) => {
      const ahora = this.actual();
      if (!vale || JSON.stringify(ahora) === JSON.stringify(antes)) return;
      if (antes && !ahora) this.terminada.set(true);
      void this.router.navigateByUrl(this.router.url, {
        onSameUrlNavigation: 'reload',
        replaceUrl: true,
      });
    });
  }

  /**
   * Avisa a las otras pestañas cuando aquí se entra o se sale, y las escucha. Sin esto, la otra
   * seguiría mostrando a quien salió, y lo que se haga ahí quedaría a nombre de quien entró (V-15).
   * El aviso no lleva datos.
   */
  vincularPestanas(): void {
    if (this.pestanas || typeof BroadcastChannel === 'undefined') return;
    const canal = (this.pestanas = new BroadcastChannel('docencia.sesion'));
    canal.onmessage = () => this.revisar();
    this.alDestruir.onDestroy(() => canal.close());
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
        this.pestanas?.postMessage('cambio');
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
        this.pestanas?.postMessage('cambio');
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
