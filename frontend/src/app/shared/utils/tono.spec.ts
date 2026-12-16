import { tono } from './tono';

// Los valores esperados salen de ejecutar `fmt`, `signo` y `tono` de legacy/ con Node.
describe('tono, igual a la app de Sheets', () => {
  it.each([
    ['AAA1001', '#f5d5c6'],
    ['FIN100-14', '#c8e7e4'],
    ['IER010', '#f1e2b3'],
    ['MAT1002', '#dde3c2'],
    ['CCC3003', '#c9e0f0'],
    ['ÑÑÑ1', '#dde3c2'],
    ['AAA1014', '#cfdcf3'],
    ['AAA1015', '#d3ead0'],
    ['AAA1002', '#e2d3f0'],
    ['AAA1005', '#f2cddb'],
    ['AAA1007', '#d7d9e6'],
    ['AAA1008', '#f0d9c4'],
    ['AAA1013', '#e8d0c9'],
  ])('%s → %s', (asignatura, color) => {
    expect(tono(asignatura)).toBe(color);
  });
});
