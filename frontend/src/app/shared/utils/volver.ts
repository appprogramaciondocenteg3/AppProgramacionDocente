/**
 * A dónde se vuelve después de entrar. `volver` viene en la dirección, que cualquiera puede escribir:
 * solo vale una ruta de esta app, y no la del propio ingreso.
 */
export function rutaInterna(volver: string | null | undefined): string {
  const vale = !!volver && /^\/(?![/\\])/.test(volver) && !/^\/ingreso(?![\w-])/.test(volver);
  return vale ? volver : '/inicio';
}
