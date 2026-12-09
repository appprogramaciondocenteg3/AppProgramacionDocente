import { TestBed } from '@angular/core/testing';

import { App } from './app';
import { EscenariosPuerto } from './core/puertos/escenarios.puerto';
import { PuertoFalso } from './features/horario/vista-de-prueba';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [{ provide: EscenariosPuerto, useValue: new PuertoFalso() }],
    }).compileComponents();
  });

  it('empieza en la pantalla de importación', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    const raiz = fixture.nativeElement as HTMLElement;
    expect(raiz.querySelector('h2')?.textContent).toContain('Importar el semestre');
    expect(raiz.querySelector('app-semana')).toBeNull();
  });
});
