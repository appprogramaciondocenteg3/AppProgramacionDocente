import { registerLocaleData } from '@angular/common';
import localeEsCl from '@angular/common/locales/es-CL';
import { LOCALE_ID } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { CifraPipe } from './cifra.pipe';

registerLocaleData(localeEsCl);

// Los valores esperados salen de ejecutar `fmt`, `signo` y `tono` de legacy/ con Node.
describe('CifraPipe, igual a la app de Sheets', () => {
  let pipe: CifraPipe;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [CifraPipe, { provide: LOCALE_ID, useValue: 'es-CL' }],
    });
    pipe = TestBed.inject(CifraPipe);
  });

  it.each([
    [0, '0', '0'],
    [0.04, '≈0', '≈0'],
    [-0.04, '≈0', '≈0'],
    [0.05, '0,1', '+0,1'],
    [0.15, '0,2', '+0,2'],
    [0.275, '0,3', '+0,3'],
    [1.005, '1', '+1'],
    [1.25, '1,3', '+1,3'],
    [2.35, '2,4', '+2,4'],
    [-2.35, '-2,4', '-2,4'],
    [4.666666666666667, '4,7', '+4,7'],
    [8.45, '8,5', '+8,5'],
    [-23.5, '-23,5', '-23,5'],
    [57.349999999999994, '57,4', '+57,4'], // a un paso del medio: se redondea como la app antigua
    [3.9499999999999997, '4', '+4'],
    [1234.56, '1.234,6', '+1.234,6'],
    [25700, '25.700', '+25.700'],
  ])('%d → %s, y con signo %s', (valor, fmt, signo) => {
    expect(pipe.transform(valor)).toBe(fmt);
    expect(pipe.transform(valor, 'signo')).toBe(signo);
  });
});
