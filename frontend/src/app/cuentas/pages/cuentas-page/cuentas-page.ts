import {
  Component,
  DestroyRef,
  computed,
  effect,
  inject,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { Observable, Subscription } from 'rxjs';
import { Falla, Respuesta } from '../../../escenario/interfaces/escenario';
import { SesionService } from '../../../shared/services/sesion.service';
import { CuentaNuevaFormulario } from '../../components/cuenta-nueva/cuenta-nueva';
import {
  ListaCuentas,
  PanelCuenta,
  ResultadoCuenta,
} from '../../components/lista-cuentas/lista-cuentas';
import { CambioCuenta, Cuenta, CuentaNueva } from '../../interfaces/cuenta';
import { CuentasService } from '../../services/cuentas.service';

/**
 * Pantalla `/cuentas`, solo para administradores: quién puede entrar a la app y con qué tipo de
 * cuenta (V-15, specs/interfaz-cuentas). Va un pedido a la vez, y cada respuesta trae la cuenta como
 * quedó. Una contraseña solo está en su campo: se borra al guardarla.
 */
@Component({
  selector: 'app-cuentas',
  imports: [CuentaNuevaFormulario, ListaCuentas],
  templateUrl: './cuentas-page.html',
  styleUrl: './cuentas-page.css',
})
export class CuentasPage {
  private readonly servicio = inject(CuentasService);
  private readonly sesion = inject(SesionService);
  private readonly alDestruir = inject(DestroyRef);

  protected readonly propia = computed(() => this.sesion.actual()?.correo ?? '');
  protected readonly cuentas = signal<Cuenta[] | null>(null);
  protected readonly falla = signal<Falla | null>(null);
  protected readonly cargando = signal(false);
  protected readonly creando = signal(false);
  protected readonly haciendo = signal<number | null>(null);
  protected readonly ocupado = computed(
    () => this.cargando() || this.creando() || this.haciendo() !== null,
  );

  protected readonly panel = signal<PanelCuenta | null>(null);
  protected readonly resultado = signal<ResultadoCuenta | null>(null);
  protected readonly fallaNueva = signal<Falla | null>(null);
  protected readonly creada = signal('');

  /** Solo se cuentan filas. */
  protected readonly cifras = computed(() => {
    const lista = this.cuentas();
    if (!lista) return null;
    const activas = lista.filter((c) => c.activa);
    const administradores = activas.filter((c) => c.tipo === 'administrador').length;
    return {
      administradores,
      lectores: activas.length - administradores,
      desactivadas: lista.length - activas.length,
    };
  });

  /**
   * Cambia con la cuenta, y con ella los campos son otros. Vaciarlos no basta: «Rehacer», del
   * navegador, devolvía la contraseña que había escrito la persona anterior.
   */
  protected readonly persona = signal(0);

  private readonly lista = viewChild(ListaCuentas);
  private readonly formulario = viewChild(CuentaNuevaFormulario);

  private pedido?: Subscription;

  constructor() {
    this.cargar();
    // Otra persona entró en otra pestaña: la página es la misma, pero lo escrito aquí no es suyo.
    let quien = this.propia();
    effect(() => {
      const ahora = this.propia();
      if (!ahora || ahora === quien) return;
      quien = ahora;
      // Un lector sale de aquí por los guards.
      if (this.sesion.puedeAdministrarCuentas()) untracked(() => this.empezarDeNuevo());
    });
  }

  private empezarDeNuevo(): void {
    this.pedido?.unsubscribe();
    this.cargando.set(false);
    this.creando.set(false);
    this.haciendo.set(null);
    this.persona.update((n) => n + 1);
    this.cargar();
  }

  protected cargar(): void {
    if (this.ocupado()) return;
    this.cargando.set(true);
    this.olvidar();
    this.panel.set(null);
    this.pedido = this.servicio
      .listar()
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe((r) => {
        this.cargando.set(false);
        this.falla.set(r.ok ? null : r.falla);
        if (r.ok) this.cuentas.set(r.valor);
      });
  }

  /** El resultado anterior era de otro panel: no debe leerse bajo el nuevo. */
  protected alCambiarPanel(panel: PanelCuenta | null): void {
    this.panel.set(panel);
    this.olvidar();
  }

  protected crear(nueva: CuentaNueva): void {
    if (this.ocupado()) return;
    this.creando.set(true);
    this.olvidar();
    this.pedido = this.servicio
      .crear(nueva)
      .pipe(takeUntilDestroyed(this.alDestruir))
      .subscribe((r) => {
        this.creando.set(false);
        if (!r.ok) return this.fallaNueva.set(r.falla);
        this.creada.set(r.valor.correo);
        this.formulario()?.limpiar();
        // En el orden de la API, por correo. Si la lista no se pudo leer, sigue sin leerse.
        this.cuentas.update(
          (lista) => lista && [...lista, r.valor].sort((a, b) => (a.correo < b.correo ? -1 : 1)),
        );
      });
  }

  protected cambiar({ cuenta, cambio }: { cuenta: Cuenta; cambio: CambioCuenta }): void {
    this.guardar(cuenta, this.servicio.cambiar(cuenta.id, cambio), (c) => {
      if ('tipo' in cambio)
        return c.tipo === 'lector' ? 'Ahora es lector.' : 'Ahora es administrador.';
      return c.activa
        ? 'Cuenta reactivada: entra con la contraseña que tenía.'
        : 'Cuenta desactivada: se cerraron sus sesiones.';
    });
  }

  protected ponerContrasena({ cuenta, contrasena }: { cuenta: Cuenta; contrasena: string }): void {
    this.guardar(
      cuenta,
      this.servicio.ponerContrasena(cuenta.id, contrasena),
      () => 'Contraseña guardada. Entrégasela tú: la app no manda correos.',
    );
  }

  private guardar(
    { id, correo }: Cuenta,
    pedido: Observable<Respuesta<Cuenta>>,
    hecho: (cuenta: Cuenta) => string,
  ): void {
    if (this.ocupado()) return;
    this.haciendo.set(id);
    this.olvidar();
    this.pedido = pedido.pipe(takeUntilDestroyed(this.alDestruir)).subscribe((r) => {
      this.haciendo.set(null);
      if (!r.ok) {
        this.resultado.set({ id, falla: r.falla });
        if (r.falla.codigo === 'contrasena_invalida') this.lista()?.corregirContrasena();
        return;
      }
      this.cuentas.update((lista) => lista && lista.map((c) => (c.id === id ? r.valor : c)));
      this.lista()?.cerrar(id);
      this.resultado.set({ id, hecho: hecho(r.valor) });
      // Quien se quitó el acceso a sí mismo sale de aquí: los guards revisan de nuevo la pantalla.
      if (correo === this.propia()) this.sesion.revisar();
    });
  }

  /** Lo que dijo el pedido anterior ya no corresponde. */
  private olvidar(): void {
    this.resultado.set(null);
    this.fallaNueva.set(null);
    this.creada.set('');
  }
}
