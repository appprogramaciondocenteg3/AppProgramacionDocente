import { Pipe, PipeTransform } from '@angular/core';

import { fmt, signo } from '../../core/modelo/formato';

/** `{{ x | fmt }}` o `{{ simulados | fmt: R }}` (divide por R): coma decimal como en la app actual. */
@Pipe({ name: 'fmt' })
export class FmtPipe implements PipeTransform {
  transform(x: number | null | undefined, divisor = 1): string {
    return fmt((x ?? 0) / (divisor || 1));
  }
}

/** Como `fmt`, con «+» cuando sube. */
@Pipe({ name: 'signo' })
export class SignoPipe implements PipeTransform {
  transform(x: number | null | undefined, divisor = 1): string {
    return signo((x ?? 0) / (divisor || 1));
  }
}
