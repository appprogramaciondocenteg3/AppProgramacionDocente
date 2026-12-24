import {
  Component,
  ElementRef,
  computed,
  input,
  linkedSignal,
  model,
  output,
  signal,
  viewChild,
} from '@angular/core';
import { Falla } from '../../../escenario/interfaces/escenario';
import { Carga } from '../../../escenario/interfaces/carga';
import { ScriptIa } from '../../interfaces/consulta';
import { EJEMPLOS, Ejemplo, esPeriodo, sqlDe } from '../../utils/ejemplos';

/** Donde se escribe la consulta, con los ejemplos. Si el SQL sirve lo decide la API. */
@Component({
  selector: 'app-editor-consulta',
  templateUrl: './editor-consulta.html',
  styleUrl: './editor-consulta.css',
})
export class EditorConsulta {
  readonly sql = model.required<string>();
  /** Los archivados. `null`: todavía no se sabe. */
  readonly periodos = input.required<Carga[] | null>();
  /** Hay una consulta en el servidor: no se puede mandar otra. */
  readonly ocupado = input.required<boolean>();
  /** La que corre se mandó desde aquí, y su resultado se va a mostrar. */
  readonly corriendo = input.required<boolean>();
  readonly falla = input.required<Falla | null>();
  /** El que entregó la IA, si es el que está en el editor, tal cual o ya editado. */
  readonly script = input.required<ScriptIa | null>();
  readonly correr = output<void>();

  protected readonly ejemplos = EJEMPLOS;
  protected readonly elegibles = computed(() =>
    (this.periodos() ?? []).filter((p) => esPeriodo(p.periodo)),
  );
  /** Parte en el más nuevo. Si la lista se lee de nuevo, sigue el elegido. */
  protected readonly periodo = linkedSignal<Carga[], string>({
    source: this.elegibles,
    computation: (lista, antes) =>
      lista.find((p) => p.periodo === antes?.value)?.periodo ?? lista[0]?.periodo ?? '',
  });
  private readonly elegido = signal<Ejemplo | null>(null);
  /** El ejemplo que está escrito, tal cual: si se edita, deja de serlo. */
  readonly intacto = computed(() => {
    const ejemplo = this.elegido();
    return ejemplo && this.sql() === sqlDe(ejemplo, this.periodo()) ? ejemplo : null;
  });
  protected readonly sinPrediccion = computed(
    () =>
      !!this.intacto()?.conPrediccion &&
      this.elegibles().find((p) => p.periodo === this.periodo())?.conPrediccion === false,
  );
  /**
   * Espera la confirmación: reemplazaría algo que no es otro ejemplo. Si el texto cambia, también
   * porque llegó un script de la IA, la pregunta ya no corresponde.
   */
  protected readonly porReemplazar = linkedSignal<string, Ejemplo | null>({
    source: this.sql,
    computation: () => null,
  });

  private readonly campo = viewChild.required<ElementRef<HTMLTextAreaElement>>('campo');

  enfocar(): void {
    this.campo().nativeElement.focus();
  }

  /** Al principio del texto: ahí un script de la IA dice qué muestra y qué supuso. */
  enfocarAlInicio(): void {
    const campo = this.campo().nativeElement;
    campo.setSelectionRange(0, 0);
    campo.scrollTop = 0;
    campo.focus();
    // Que se vean también la nota de arriba y «Correr»: al enfocar basta con que asome el campo.
    campo.form!.scrollIntoView?.({ block: 'nearest' });
  }

  protected escribir(texto: string): void {
    this.sql.set(texto);
    this.porReemplazar.set(null);
  }

  protected elegir(ejemplo: Ejemplo): void {
    if (this.sql().trim() && !this.intacto()) return this.porReemplazar.set(ejemplo);
    this.poner(ejemplo);
  }

  protected reemplazar(ejemplo: Ejemplo): void {
    this.poner(ejemplo);
    this.campo().nativeElement.focus(); // los botones de la pregunta desaparecen
  }

  protected conservar(): void {
    this.porReemplazar.set(null);
    this.campo().nativeElement.focus();
  }

  private poner(ejemplo: Ejemplo): void {
    this.elegido.set(ejemplo);
    this.escribir(sqlDe(ejemplo, this.periodo()));
  }

  protected cambiarPeriodo(periodo: string): void {
    const ejemplo = this.intacto();
    this.periodo.set(periodo);
    if (ejemplo) this.poner(ejemplo);
  }

  protected enviar(evento: Event): void {
    evento.preventDefault();
    if (!this.ocupado()) this.correr.emit();
  }
}
