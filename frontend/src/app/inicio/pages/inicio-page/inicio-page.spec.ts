import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting, HttpTestingController } from '@angular/common/http/testing';
import { describe, it, expect, beforeEach } from 'vitest';
import { InicioPage } from './inicio-page';
import { conCuenta, sesionDe } from '../../../shared/pruebas/cuenta';
import { SesionService } from '../../../shared/services/sesion.service';

describe('Inicio', () => {
  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [
        conCuenta('administrador'),
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
      ],
    });
  });

  it('permite comenzar sin enviar datos ni cargar un escenario automáticamente', () => {
    const fixture = TestBed.createComponent(InicioPage);
    fixture.detectChanges();
    const host: HTMLElement = fixture.nativeElement;
    expect(host.querySelector('a[href="/importar"]')).toBeTruthy();
    expect(host.textContent).toContain('Probar con datos ficticios');
    TestBed.inject(HttpTestingController).verify();
  });

  it('ofrece un reintento si no se pudo descargar el ejemplo', () => {
    const fixture = TestBed.createComponent(InicioPage);
    fixture.detectChanges();
    const host: HTMLElement = fixture.nativeElement;
    const boton = host.querySelector<HTMLButtonElement>('.acciones button')!;
    boton.click();
    fixture.detectChanges();
    expect(boton.disabled).toBe(true);
    const http = TestBed.inject(HttpTestingController);
    http.expectOne('ejemplo/planilla.xlsx').flush(null, { status: 404, statusText: 'Not Found' });
    fixture.detectChanges();
    expect(host.querySelector('[role=alert]')?.textContent).toContain('No se pudo abrir');
    expect(boton.disabled).toBe(false);
    http.verify();
  });

  it('a un lector no le ofrece importar ni probar el ejemplo', () => {
    sessionStorage.clear();
    TestBed.inject(SesionService).actual.set(sesionDe('lector'));
    const fixture = TestBed.createComponent(InicioPage);
    fixture.detectChanges();
    const host: HTMLElement = fixture.nativeElement;
    expect(host.querySelector('a[href="/importar"]')).toBeNull();
    expect(host.querySelector('button')).toBeNull();
    expect(host.textContent).toContain('tu cuenta es de lector');
    expect(host.querySelector('a.principal[href="/escenarios"]')?.textContent).toContain(
      'Elegir un horario',
    );
  });
});
