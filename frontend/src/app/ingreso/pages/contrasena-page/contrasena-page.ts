import {
  Component,
  ElementRef,
  Injector,
  afterNextRender,
  computed,
  inject,
  input,
  signal,
  viewChild,
  viewChildren,
} from '@angular/core';
import { Router, RouterLink } from '@angular/router';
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

  private readonly campos = viewChildren(CampoContrasena);
  private readonly titulo = viewChild<ElementRef<HTMLElement>>('titulo');

  constructor() {
    afterNextRender(() => this.campos()[0]?.enfocar());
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
    this.sesion.cambiarContrasena(this.actual(), this.nueva()).subscribe((r) => {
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
