import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { of } from 'rxjs';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { Entrada, Escenario } from '../../../escenario/interfaces/escenario';
import { EscenarioService } from '../../../escenario/services/escenario.service';
import { MoverService } from '../../services/mover.service';
import { PanelService } from '../../services/panel.service';
import { Objetivo } from '../../utils/objetivos';
import { Buscador } from './buscador';
import { conCuenta } from '../../../shared/pruebas/cuenta';

const clase = (paralelo: string) =>
  ({ paralelo, bloque: 1, actividad: 'CATEDRA', profesor: '' }) as Entrada;
const DATOS = {
  escenarioId: 'abc',
  version: 2,
  asignaturas: [],
  catalogo: { entradas: [clase('AAA-1'), clase('BBB-1')], cursoParalelos: { AAA: ['AAA-1'] } },
} as unknown as Escenario;

/** Lo que responde `/choques/pares`; `replicas` no es 20 para que se note un número fijo. */
const pares = (version: number) => ({
  ok: true,
  valor: {
    version,
    replicas: 4,
    pares: [
      {
        a: 'AAA-1',
        b: 'BBB-1',
        alumnos: 12,
        servicio: false,
        bloques: [{ idBloque: 1, alumnos: 12 }],
      },
    ],
  },
});

describe('Buscador de clases para mover', () => {
  // jsdom no implementa los métodos de <dialog>.
  const original = {
    showModal: HTMLDialogElement.prototype.showModal,
    close: HTMLDialogElement.prototype.close,
  };
  beforeEach(() => {
    HTMLDialogElement.prototype.showModal = vi.fn();
    HTMLDialogElement.prototype.close = vi.fn();
  });
  afterEach(() => Object.assign(HTMLDialogElement.prototype, original));

  async function abrir(version: number) {
    TestBed.configureTestingModule({
      providers: [
        conCuenta('administrador'),
        provideRouter([]),
        { provide: MoverService, useValue: { objetivo: signal<Objetivo>('choques') } },
        {
          provide: PanelService,
          useValue: { diagnosticos: signal({ valor: null, falla: null }), reintentar: vi.fn() },
        },
        {
          provide: EscenarioService,
          useValue: {
            pares: () => of(pares(version)),
            leerPrediccion: () => of({ ok: true, valor: { parametros: { INGRESOS: { ICI: 0 } } } }),
          },
        },
      ],
    });
    const fixture = TestBed.createComponent(Buscador);
    fixture.componentRef.setInput('datos', DATOS);
    await fixture.whenStable();
    return fixture;
  }

  it('lista las clases con choque en alumnos y entrega la elegida', async () => {
    const fixture = await abrir(2);
    const host: HTMLElement = fixture.nativeElement;
    const elegida = vi.fn();
    fixture.componentInstance.comparar.subscribe(elegida);
    const filas = host.querySelectorAll<HTMLButtonElement>('.resultado');
    expect(filas.length).toBe(2);
    expect(filas[0].querySelector('strong')?.textContent).toBe('3 con choque');
    expect(host.textContent).toContain('0 alumnos nuevos en todas las carreras');
    filas[0].click();
    expect(elegida).toHaveBeenCalledWith(DATOS.catalogo.entradas[0]);
  });

  it('no muestra los choques de otra versión del horario', async () => {
    const host: HTMLElement = (await abrir(3)).nativeElement;
    expect(host.querySelectorAll('.resultado').length).toBe(0);
    expect(host.textContent).toContain('El horario cambió');
  });
});
