import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { ImportarService } from '../../../escenario/services/importar.service';
import { Resultado } from '../../../escenario/interfaces/importacion';
import { InformeVista } from '../../components/informe-vista/informe-vista';

/** Pantalla `/importar`: elegir el XLSX, subirlo y mostrar el informe (specs/interfaz-importar). */
@Component({
  selector: 'app-importar',
  imports: [InformeVista, RouterLink],
  templateUrl: './importar-page.html',
  styleUrl: './importar-page.css',
})
export class ImportarPage {
  private readonly servicio = inject(ImportarService);

  protected readonly archivo = signal<File | null>(null);
  protected readonly subiendo = signal(false);
  protected readonly resultado = signal<Resultado | null>(null);

  protected elegir(entrada: HTMLInputElement): void {
    const elegido = entrada.files?.[0];
    entrada.value = ''; // así elegir el mismo archivo, ya corregido, también cuenta
    if (!elegido) return;
    this.archivo.set(elegido);
    this.resultado.set(null);
  }

  protected importar(): void {
    const archivo = this.archivo();
    if (!archivo || this.subiendo()) return;
    this.subiendo.set(true);
    this.resultado.set(null);
    this.servicio.importar(archivo).subscribe((resultado) => {
      this.resultado.set(resultado);
      this.subiendo.set(false);
    });
  }
}
