import { TestBed } from '@angular/core/testing';

import { EscenariosPuerto } from '../../core/puertos/escenarios.puerto';
import { HorarioStore } from '../horario/horario.store';
import { PuertoFalso } from '../horario/vista-de-prueba';
import { Semana } from './semana';

describe('Semana', () => {
  async function montar() {
    TestBed.configureTestingModule({
      imports: [Semana],
      providers: [HorarioStore, { provide: EscenariosPuerto, useValue: new PuertoFalso() }],
    });
    const store = TestBed.inject(HorarioStore);
    await store.importar([new File(['x'], 'clases.csv')], 20);
    const fixture = TestBed.createComponent(Semana);
    await fixture.whenStable();
    return { fixture, store, raiz: fixture.nativeElement as HTMLElement };
  }

  it('muestra 7 bloques × 5 días, las clases visibles y la clave protegida', async () => {
    const { raiz } = await montar();
    expect(raiz.querySelectorAll('td').length).toBe(35);
    expect(raiz.querySelector('[data-bloque="0"]')?.textContent).toContain('AAA1001-01');
    expect(raiz.querySelector('[data-bloque="24"]')?.textContent).toContain('clave protegida');
  });

  it('en modo Mover muestra el Δ por semestre (÷R) y marca los destinos con avisos', async () => {
    const { fixture, store, raiz } = await montar();
    await store.elegirClase(store.clasesPorBloque().get(0)![0]);
    await fixture.whenStable();
    const destino = raiz.querySelector('[data-bloque="2"]')!;
    expect(destino.querySelector('.delta')?.textContent?.trim()).toBe('-2'); // -40 simulados / R = 20
    expect(destino.className).toContain('mejora');
    const conAviso = raiz.querySelector('[data-bloque="3"]')!;
    expect(conAviso.className).toContain('conflicto');
    expect(conAviso.getAttribute('title')).toBe('ANA no está disponible en ese bloque');
    expect(raiz.querySelector('[data-bloque="7"]')?.textContent).toContain('ya tiene clase');
  });

  it('muestra los textos importados como texto, sin interpretarlos como HTML', async () => {
    const { fixture, store, raiz } = await montar();
    const v = store.vista()!;
    store.vista.set({ ...v, clases: [{ ...v.clases[0], paralelo: '<img src=x onerror=alert(1)>' }],
                      paralelos: [{ ...v.paralelos[0], paralelo: '<img src=x onerror=alert(1)>' }] });
    await fixture.whenStable();
    const celda = raiz.querySelector('[data-bloque="0"]')!;
    expect(celda.querySelector('img')).toBeNull();
    expect(celda.textContent).toContain('<img src=x onerror=alert(1)>');
  });
});
