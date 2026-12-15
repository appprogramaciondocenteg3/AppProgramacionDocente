import { formatNumber } from '@angular/common';
import { LOCALE_ID, Pipe, PipeTransform, inject } from '@angular/core';

/**
 * Una cifra como la escribía la app de Sheets (R-MET-07): un decimal, coma decimal, punto de
 * miles y «≈0» si redondea a 0 sin serlo. Solo da formato: las cifras ya vienen calculadas.
 *
 * `| cifra` es `fmt` y `| cifra: 'signo'` es `signo` (un «+» delante si es positiva).
 * Origen: PF_App.html › fmt y signo
 */
@Pipe({ name: 'cifra' })
export class CifraPipe implements PipeTransform {
  private readonly idioma = inject(LOCALE_ID);

  transform(valor: number, modo?: 'signo'): string {
    if (valor === 0) return '0';
    // El signo va aparte: así −2,35 se redondea igual que 2,35.
    // Se redondea como `pfFmt_`: `formatNumber` solo daría 57,3 para 57,349999999999994.
    const redondeado = Math.round(Math.abs(valor) * 10) / 10;
    const absoluto = formatNumber(redondeado, this.idioma, '1.0-1');
    if (absoluto === '0') return '≈0';
    if (valor < 0) return `-${absoluto}`;
    return modo === 'signo' ? `+${absoluto}` : absoluto;
  }
}
