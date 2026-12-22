import { Component, DestroyRef, computed, effect, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { finalize, switchMap } from 'rxjs';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';

import { EscenarioService } from '../../../escenario/services/escenario.service';
import { Diagnosticos, Escenario } from '../../../escenario/interfaces/escenario';
import { ImportarService } from '../../../escenario/services/importar.service';
import { SesionService } from '../../../shared/services/sesion.service';
import { ListaAvisos } from '../../../shared/components/lista-avisos/lista-avisos';

@Component({
  selector: 'app-inicio',
  imports: [RouterLink, ListaAvisos],
  templateUrl: './inicio-page.html',
  styleUrl: './inicio-page.css',
})
export class InicioPage {
  /** Un lector solo mira (specs/interfaz-ingreso). */
  protected readonly editable = inject(SesionService).puedeEditar;
  protected readonly portada = computed(() => {
    const d = this.datos();
    const editable = this.editable();
    if (!d)
      return editable
        ? {
            titulo: 'Planifica tu semestre',
            texto: 'Desde la planilla de cursos hasta la revisión de salas, profesores y choques.',
          }
        : {
            titulo: 'Revisa el horario del semestre',
            texto:
              'La semana, sus choques y sus diagnósticos. Con tu cuenta puedes ver, pero no cambiar.',
          };
    if (d.fotografia)
      return {
        titulo: 'Revisa tu horario',
        texto: editable
          ? 'Revisa los conflictos de toda la semana antes de mover una clase.'
          : 'Revisa la semana y los conflictos que quedan. Con tu cuenta puedes ver, pero no cambiar.',
      };
    return editable
      ? {
          titulo: 'Prepara la predicción',
          texto: 'Revisa la importación y define cuántos alumnos nuevos esperas para cada carrera.',
        }
      : {
          titulo: 'Revisa tu horario',
          texto: 'Las cifras de alumnos se verán cuando un administrador genere la predicción.',
        };
  });
  /** Lo que un lector puede abrir. */
  protected readonly paraVer = [
    ['Horario', 'La semana, con el detalle de cada clase y sus choques.', '/horario'],
    ['Diagnósticos', 'Lo que hay que revisar en todo el horario.', '/diagnosticos'],
    ['Profesores', 'La carga de cada profesor y los casos dudosos.', '/profesores'],
    ['Predicción', 'Los alumnos que se esperan en cada asignatura.', '/prediccion'],
  ];
  protected readonly anterior = (() => {
    try {
      return sessionStorage.getItem('docencia.ultimo');
    } catch {
      return null;
    }
  })();
  protected readonly clases = computed(
    () => this.datos()?.catalogo.entradas.filter((e) => !e.replica).length ?? 0,
  );
  protected incrementar = (n: number) => n + 1;
  protected revisar() {
    const panel = document.getElementById('revision');
    panel?.querySelector('details')?.setAttribute('open', '');
    panel?.focus();
    panel?.scrollIntoView({ block: 'start' });
  }
  private api = inject(EscenarioService);
  private http = inject(HttpClient);
  private importar = inject(ImportarService);
  private router = inject(Router);
  private destroy = inject(DestroyRef);
  readonly escenario = input<string>();
  protected id = computed(() => this.escenario() || this.api.ultimo());
  protected datos = signal<Escenario | null>(null);
  protected diag = signal<Diagnosticos | null>(null);
  protected error = signal('');
  protected falloDiag = signal(false);
  protected creando = signal(false);
  protected intento = signal(0);
  protected avisos = computed(() => {
    const i = this.datos()?.informe;
    return i ? [...i.errores, ...i.avisos] : [];
  });
  protected omitidas = computed(
    () => this.avisos().filter((a) => a.nivel.startsWith('salto_')).length,
  );
  constructor() {
    effect((cleanup) => {
      const id = this.id();
      this.intento();
      this.datos.set(null);
      this.diag.set(null);
      this.error.set('');
      this.falloDiag.set(false);
      if (!id) return;
      const sub = this.api.leer(id).subscribe((r) => {
        if (!r.ok) {
          this.error.set(r.falla.mensaje);
          return;
        }
        this.datos.set(r.valor);
      });
      const diagnostico = this.api.diagnosticos(id).subscribe((r) => {
        if (r.ok) this.diag.set(r.valor);
        else this.falloDiag.set(true);
      });
      cleanup(() => {
        sub.unsubscribe();
        diagnostico.unsubscribe();
      });
    });
  }
  protected ejemplo() {
    if (this.creando()) return;
    this.error.set('');
    this.creando.set(true);
    this.http
      .get('ejemplo/planilla.xlsx', { responseType: 'blob' })
      .pipe(
        switchMap((blob) => this.importar.importar(new File([blob], 'ejemplo.xlsx'))),
        takeUntilDestroyed(this.destroy),
        finalize(() => this.creando.set(false)),
      )
      .subscribe({
        next: (r) => {
          if (r.tipo === 'cargada')
            void this.router.navigate(['/inicio'], { queryParams: { escenario: r.escenarioId } });
          else this.error.set('No se pudo importar el ejemplo. Vuelve a intentarlo.');
        },
        error: () => this.error.set('No se pudo abrir el ejemplo. Revisa la conexión local.'),
      });
  }
}
