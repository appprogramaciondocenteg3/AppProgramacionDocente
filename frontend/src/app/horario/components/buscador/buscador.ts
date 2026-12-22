import { repartoEnAlumnos } from '../../../escenario/utils/reparto';
import {
  Component,
  ElementRef,
  afterNextRender,
  computed,
  effect,
  inject,
  input,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { from, concatMap } from 'rxjs';
import { RouterLink } from '@angular/router';
import { ChoquesPares, Entrada, Escenario, Reparto } from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { CifraPipe } from '../../../shared/pipes/cifra.pipe';
import { nombreBloque, nombreActividad } from '../../../shared/utils/bloques';
import { MoverService } from '../../services/mover.service';
import { PanelService } from '../../services/panel.service';
import { buscarClases } from '../../utils/objetivos';
import { asignaturasPorParalelo } from '../../utils/filtros';
import { SelectorObjetivo } from '../objetivo/objetivo';

@Component({
  selector: 'app-buscador',
  imports: [CifraPipe, SelectorObjetivo, RouterLink],
  templateUrl: './buscador.html',
  styleUrl: './buscador.css',
})
export class Buscador {
  readonly datos = input.required<Escenario>();
  readonly cerrar = output<void>();
  readonly comparar = output<Entrada>();
  private dialogo = viewChild.required<ElementRef<HTMLDialogElement>>('dialogo');
  private api = inject(EscenarioService);
  protected mover = inject(MoverService);
  protected panel = inject(PanelService);
  protected nombreBloque = nombreBloque;
  protected actividad = nombreActividad;
  protected filtro = signal('');
  protected pares = signal<ChoquesPares | null>(null);
  protected error = signal('');
  protected pendientes = signal(0);
  protected fallos = signal(0);
  protected sinIngresos = signal(false);
  protected reintento = signal(0);
  private repartos = signal<Reparto[]>([]);
  protected nombres = computed(() => {
    const d = this.datos(),
      cursos = asignaturasPorParalelo(d.catalogo);
    return new Map(
      [...cursos].map(([p, c]) => [p, d.asignaturas.find((a) => a.asignatura === c)?.nombre ?? c]),
    );
  });
  protected cursos = computed(() =>
    Object.entries(this.datos().catalogo.cursoParalelos)
      .filter(([, ps]) => ps.length > 1)
      .map(([c]) => c),
  );
  protected necesitaReparto = computed(() =>
    ['ventanas', 'equilibrio'].includes(this.mover.objetivo()),
  );
  protected candidatos = computed(() =>
    buscarClases(
      this.datos().catalogo.entradas,
      this.mover.objetivo(),
      this.pares(),
      this.panel.diagnosticos().valor,
      this.repartos(),
    ),
  );
  protected visibles = computed(() => {
    const q = this.filtro().trim().toLowerCase();
    return this.candidatos().filter(({ clase: e, motivo }) =>
      [e.paralelo, this.nombres().get(e.paralelo), e.profesor, motivo]
        .join(' ')
        .toLowerCase()
        .includes(q),
    );
  });
  private fuente = computed(() => (this.necesitaReparto() ? 'reparto' : this.mover.objetivo()));
  constructor() {
    afterNextRender(() => this.dialogo().nativeElement.showModal());
    effect((limpiar) => {
      const d = this.datos();
      const sub = this.api.leerPrediccion(d.escenarioId).subscribe((r) => {
        if (r.ok) {
          const ingresos = Object.values(r.valor.parametros.INGRESOS);
          this.sinIngresos.set(!!ingresos.length && ingresos.every((v) => v === 0));
        }
      });
      limpiar(() => sub.unsubscribe());
    });
    effect((limpiar) => {
      const d = this.datos(),
        o = this.fuente();
      this.reintento();
      this.error.set('');
      this.pendientes.set(0);
      this.fallos.set(0);
      if (o === 'docente') return;
      if (o === 'choques') {
        this.pares.set(null);
        const sub = this.api.pares(d.escenarioId).subscribe((r) => {
          if (r.ok && r.valor.version === d.version) this.pares.set(r.valor);
          else this.error.set(r.ok ? 'El horario cambió. Vuelve a cargarlo.' : r.falla.mensaje);
        });
        limpiar(() => sub.unsubscribe());
        return;
      }
      this.repartos.set([]);
      this.pendientes.set(this.cursos().length);
      const sub = from(this.cursos())
        .pipe(concatMap((c) => this.api.reparto(d.escenarioId, c)))
        .subscribe((r) => {
          this.pendientes.update((n) => n - 1);
          if (!r.ok || r.valor.version !== d.version) {
            this.fallos.update((n) => n + 1);
            return;
          }
          const reparto = repartoEnAlumnos(r.valor).reparto;
          if (reparto) this.repartos.update((lista) => [...lista, reparto]);
        });
      limpiar(() => sub.unsubscribe());
    });
  }
  protected salir(e?: Entrada) {
    this.dialogo().nativeElement.close();
    if (e) this.comparar.emit(e);
    else this.cerrar.emit();
  }
}
