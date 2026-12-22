import { rutaInterna } from './volver';

describe('rutaInterna', () => {
  it('deja pasar una ruta de la app, con sus parámetros', () => {
    expect(rutaInterna('/horario?escenario=abc&clase=AAA-01')).toBe(
      '/horario?escenario=abc&clase=AAA-01',
    );
  });

  it('con `volver` repetido en la dirección, que llega como lista, va a Inicio', () => {
    expect(rutaInterna(['/horario', '/profesores'] as unknown as string)).toBe('/inicio');
  });

  it.each([
    undefined,
    '',
    '//otro.sitio',
    '/\\otro.sitio',
    'https://otro.sitio',
    'javascript:alert(1)',
    'horario',
    '/ingreso',
    '/ingreso?volver=/horario',
    '/ingreso/contrasena',
    '/ingreso;a=1',
    '/%69ngreso',
    '/%',
    '/horario?x=%',
    '/horario(aux:x)',
  ])('con «%s» va a Inicio', (volver) => {
    expect(rutaInterna(volver)).toBe('/inicio');
  });
});
