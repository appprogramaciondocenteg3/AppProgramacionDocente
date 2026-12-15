import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';

@Component({
  imports: [RouterOutlet],
  selector: 'app-root',
  template: `
    <header>Programación docente</header>
    <main><router-outlet /></main>
  `,
  styles: `
    header {
      padding: 10px 20px;
      font-weight: 600;
      background: var(--papel);
      border-bottom: 1px solid var(--linea);
    }
    main {
      max-width: 1000px;
      margin: 0 auto;
      padding: 28px 20px 64px;
    }
    @media (max-width: 600px) {
      header {
        padding-inline: 16px;
      }
      main {
        padding: 20px 16px 48px;
      }
    }
  `,
})
export class App {}
