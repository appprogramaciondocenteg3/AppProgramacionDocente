import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  inject,
  input,
  signal,
  viewChild,
} from '@angular/core';
import { Router } from '@angular/router';
import { Falla } from '../../../escenario/interfaces/escenario';
import { SesionService } from '../../../shared/services/sesion.service';
import { rutaInterna } from '../../../shared/utils/volver';
import { CampoContrasena } from '../../../shared/components/campo-contrasena/campo-contrasena';

/**
 * Pantalla `/ingreso?volver=<ruta>`: el correo y la contraseña (specs/interfaz-ingreso). Si la cuenta
 * tiene que cambiar su contraseña, el guard de la pantalla a la que vuelve la lleva a cambiarla.
 */
@Component({
  selector: 'app-ingreso',
  imports: [CampoContrasena],
  templateUrl: './ingreso-page.html',
  styleUrls: ['../../formulario.css', '../../../shared/components/campo-contrasena/campo.css'],
})
export class IngresoPage {
  protected readonly sesion = inject(SesionService);
  private readonly router = inject(Router);
  private readonly inyector = inject(Injector);

  /** A dónde iba, desde la dirección. */
  readonly volver = input<string>();

  protected readonly correo = signal('');
  protected readonly contrasena = signal('');
  protected readonly esperando = signal(false);
  protected readonly falla = signal<Falla | null>(null);

  private readonly campoCorreo = viewChild<ElementRef<HTMLInputElement>>('campoCorreo');
  private readonly campoContrasena = viewChild(CampoContrasena);

  constructor() {
    this.enfocarCorreo();
  }

  private enfocarCorreo(): void {
    afterNextRender(() => this.campoCorreo()?.nativeElement.focus(), { injector: this.inyector });
  }

  protected entrar(evento: Event): void {
    evento.preventDefault();
    if (this.esperando()) return;
    this.esperando.set(true);
    this.falla.set(null);
    this.sesion.entrar(this.correo().trim(), this.contrasena()).subscribe((r) => {
      this.esperando.set(false);
      if (r.ok) return this.seguir();
      this.falla.set(r.falla);
      this.campoContrasena()?.enfocar();
    });
  }

  /** No se pudo saber si ya había una sesión. */
  protected reintentar(): void {
    if (this.esperando()) return;
    this.esperando.set(true);
    this.sesion.preguntar().subscribe((s) => {
      this.esperando.set(false);
      if (s) this.seguir();
      else if (!this.sesion.falla()) this.enfocarCorreo(); // «Reintentar» desaparece
    });
  }

  private seguir(): void {
    void this.router.navigateByUrl(rutaInterna(this.volver()), { replaceUrl: true });
  }
}
