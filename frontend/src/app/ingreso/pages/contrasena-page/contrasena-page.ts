import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  signal,
  untracked,
  viewChild,
  viewChildren,
} from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { Subscription } from 'rxjs';
import { SesionService } from '../../../shared/services/sesion.service';
import { rutaInterna } from '../../../shared/utils/volver';
import { CampoContrasena } from '../../../shared/components/campo-contrasena/campo-contrasena';

/**
 * Pantalla `/ingreso/contrasena?volver=<ruta>`: cambiar la propia contraseña. Es obligatoria la
 * primera vez que alguien entra. Lo que vale una contraseña lo decide la API (specs/interfaz-ingreso).
 */
@Component({
  selector: 'app-contrasena',
  imports: [CampoContrasena, RouterLink],
  templateUrl: './contrasena-page.html',
  styleUrl: '../../formulario.css',
})
export class ContrasenaPage {
  protected readonly sesion = inject(SesionService);
  private readonly router = inject(Router);
  private readonly inyector = inject(Injector);

  /** A dónde iba, desde la dirección. */
  readonly volver = input<string>();

  protected readonly actual = signal('');
  protected readonly nueva = signal('');
  protected readonly repetida = signal('');
  protected readonly esperando = signal(false);
  protected readonly falla = signal('');
  protected readonly lista = signal(false);
  protected readonly obligatoria = computed(() => !!this.sesion.actual()?.debeCambiarContrasena);
  protected readonly destino = computed(() => this.router.parseUrl(rutaInterna(this.volver())));

  /**
   * Cambia con la cuenta, y con ella el formulario entero es otro. Vaciar los campos no basta:
   * «Rehacer», del navegador, devolvería las contraseñas que escribió la persona anterior.
   */
  protected readonly persona = signal(0);

  private readonly campos = viewChildren(CampoContrasena);
  private readonly titulo = viewChild<ElementRef<HTMLElement>>('titulo');
  private pedido?: Subscription;

  constructor() {
    this.enfocarPrimero();
    // Otra persona entró en otra pestaña: la página es la misma, pero lo escrito aquí no es suyo.
    let quien = this.sesion.actual()?.correo;
    effect(() => {
      const ahora = this.sesion.actual()?.correo;
      if (!ahora || ahora === quien) return; // sin nadie, los guards llevan al ingreso
      quien = ahora;
      untracked(() => this.empezarDeNuevo());
    });
  }

  private empezarDeNuevo(): void {
    this.pedido?.unsubscribe(); // era de la persona anterior
    this.actual.set('');
    this.nueva.set('');
    this.repetida.set('');
    this.esperando.set(false);
    this.falla.set('');
    this.lista.set(false);
    this.persona.update((n) => n + 1);
    this.enfocarPrimero();
  }

  private enfocarPrimero(): void {
    afterNextRender(() => this.campos()[0]?.enfocar(), { injector: this.inyector });
  }

  protected guardar(evento: Event): void {
    evento.preventDefault();
    if (this.esperando()) return;
    if (this.nueva() !== this.repetida()) {
      this.falla.set('Las dos contraseñas nuevas no son iguales.');
      this.campos()[2]?.enfocar();
      return;
    }
    this.esperando.set(true);
    this.falla.set('');
    this.pedido = this.sesion.cambiarContrasena(this.actual(), this.nueva()).subscribe((r) => {
      this.esperando.set(false);
      if (r.ok) {
        this.lista.set(true);
        // El formulario desaparece: el foco va al resultado, que así también se anuncia.
        afterNextRender(() => this.titulo()?.nativeElement.focus(), { injector: this.inyector });
        return;
      }
      this.falla.set(r.falla.mensaje);
      this.campos()[r.falla.codigo === 'contrasena_actual_incorrecta' ? 0 : 1]?.enfocar();
    });
  }
}
