import { TestBed } from '@angular/core/testing';

import { EscenariosPuerto } from '../../core/puertos/escenarios.puerto';
import { HorarioStore } from './horario.store';
import { PuertoFalso } from './vista-de-prueba';

describe('HorarioStore', () => {
  let store: HorarioStore;
  let puerto: PuertoFalso;

  beforeEach(async () => {
    puerto = new PuertoFalso();
    TestBed.configureTestingModule({ providers: [HorarioStore, { provide: EscenariosPuerto, useValue: puerto }] });
    store = TestBed.inject(HorarioStore);
    await store.importar([new File(['x'], 'clases.csv')], 20);
  });

  it('importa, carga la vista y marca el primer semestre (R-UI-02)', () => {
    expect(store.vista()?.version).toBe(1);
    expect([...store.asignaturasVisibles()]).toEqual(['AAA1001']);
    // La anotación de la réplica no es otra clase; BBB2001 es del semestre 2 y no se ve.
    expect(store.clasesPorBloque().get(0)?.map((c) => c.sala)).toEqual(['S1']);
    expect(store.clasesPorBloque().get(1)).toBeUndefined();
  });

  it('una importación rechazada deja el informe y no crea el horario', async () => {
    store.vista.set(null);
    await store.importar([], 20);
    expect(store.vista()).toBeNull();
    expect(store.informe()[0].motivo).toBe('Falta la tabla clases');
    expect(store.mensaje()?.tipo).toBe('error');
  });

  it('elegir una clase entra en modo Mover con el Δ de cada destino', async () => {
    await store.elegirClase(store.clasesPorBloque().get(0)![0]);
    expect(store.modo()).toBe('mover');
    expect(store.sugerenciaPorDestino().get(2)?.deltaAlumnosConChoque).toBe(-40);
    await store.elegirClase(store.clasesPorBloque().get(0)![0]); // la misma otra vez: descarta
    expect(store.modo()).toBe('normal');
  });

  it('no evalúa el origen ni los bloques donde el paralelo ya tiene clase', async () => {
    await store.elegirClase(store.clasesPorBloque().get(0)![0]);
    await store.elegirDestino(0);
    await store.elegirDestino(7);
    expect(store.destino()).toBeNull();
  });

  it('evalúa un destino y propone la misma sala si está libre', async () => {
    await store.elegirClase(store.clasesPorBloque().get(0)![0]);
    await store.elegirDestino(2);
    expect(store.evaluacion()?.resumen.hacia).toBe('Lu 5 - 6');
    expect(store.salaElegida()).toBe('S1');
  });

  it('aplica con la versión vigente, recarga y muestra cuántos alumnos cambian por semestre', async () => {
    await store.elegirClase(store.clasesPorBloque().get(0)![0]);
    await store.elegirDestino(2);
    await store.aplicar();
    expect(puerto.aplicados).toEqual([{ paralelo: 'AAA1001-01', bloqueDesde: 0, bloqueHasta: 2, sala: 'S1', version: 1 }]);
    expect(store.vista()?.version).toBe(2);
    expect(store.modo()).toBe('normal');
    expect(store.movimientosAplicados()).toBe(1);
    expect(store.mensaje()?.texto).toBe(
      'AAA1001-01: Lu 1 - 2 → Lu 5 - 6, sala S1 + su réplica. Al repartir de nuevo cambian 2 alumnos; ' +
        'alumnos con choque: -2.');
  });

  it('si otro cambio llegó antes (409), no aplica, recarga y lo explica', async () => {
    puerto.conflictoDeVersion = true;
    await store.elegirClase(store.clasesPorBloque().get(0)![0]);
    await store.elegirDestino(2);
    await store.aplicar();
    expect(store.vista()?.version).toBe(7);
    expect(store.modo()).toBe('normal');
    expect(store.mensaje()).toEqual({ tipo: 'error', texto: 'El horario cambió desde que lo cargaste.' });
  });
});
