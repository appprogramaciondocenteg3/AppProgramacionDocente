import { Component, computed, effect, inject, signal } from '@angular/core';
import {
  IsActiveMatchOptions,
  Router,
  RouterLink,
  RouterLinkActive,
  RouterOutlet,
} from '@angular/router';
import { EscenarioService } from './escenario/services/escenario.service';
import { SesionService } from './shared/services/sesion.service';

/** El marco: la cabecera con sus pantallas y la cuenta, y la página. */
@Component({
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  selector: 'app-root',
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly sesion = inject(SesionService);
  private readonly router = inject(Router);
  /** Con la contraseña por cambiar no se puede ir a ninguna pantalla. */
  protected readonly conPantallas = computed(
    () => this.sesion.actual()?.debeCambiarContrasena === false,
  );
  protected readonly saliendo = signal(false);
  protected readonly fallaAlSalir = signal('');

  constructor() {
    this.sesion.vincularPestanas();
    // «Tu sesión sigue abierta» deja de ser cierto si la sesión terminó por otro lado.
    effect(() => {
      if (!this.sesion.actual()) this.fallaAlSalir.set('');
    });
    effect(() => {
      const id = this.ultimo();
      if (id) {
        try {
          sessionStorage.setItem('docencia.ultimo', id);
        } catch {
          /* El enlace sigue funcionando sin almacenamiento. */
        }
      }
    });
  }
  /** Al elegir otro escenario, «Predicción» y «Horario» siguen siendo la pantalla actual. */
  protected readonly sinParametros: IsActiveMatchOptions = {
    paths: 'subset',
    queryParams: 'ignored',
    matrixParams: 'ignored',
    fragment: 'ignored',
  };
  protected readonly ultimo = inject(EscenarioService).ultimo;

  protected cambiarContrasena(): void {
    const volver = this.router.url.startsWith('/ingreso') ? undefined : this.router.url;
    void this.router.navigate(['/ingreso/contrasena'], { queryParams: { volver } });
  }

  protected salir(): void {
    if (this.saliendo()) return;
    this.saliendo.set(true);
    this.fallaAlSalir.set('');
    this.sesion.salir().subscribe((r) => {
      this.saliendo.set(false);
      if (!r.ok) return this.fallaAlSalir.set(r.falla.mensaje);
      // Quien entre después en esta pestaña no sigue con el horario de quien salió.
      this.ultimo.set(undefined);
      try {
        sessionStorage.removeItem('docencia.ultimo');
      } catch {
        /* Sin almacenamiento no hay nada que borrar. */
      }
      void this.router.navigateByUrl('/ingreso');
    });
  }
}
