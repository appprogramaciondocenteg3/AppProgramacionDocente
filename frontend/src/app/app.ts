import { Component, effect, inject } from '@angular/core';
import { IsActiveMatchOptions, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { EscenarioService } from './escenario/services/escenario.service';

/** El marco: la cabecera con sus pantallas y la página. */
@Component({
  imports: [RouterLink, RouterLinkActive, RouterOutlet],
  selector: 'app-root',
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  constructor() {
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
}
