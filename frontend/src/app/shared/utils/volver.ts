import { DefaultUrlSerializer } from '@angular/router';

const rutas = new DefaultUrlSerializer();

/**
 * A dónde se vuelve después de entrar. `volver` viene en la dirección, que cualquiera puede escribir:
 * solo vale una ruta de esta app que el router sepa leer, y no la del propio ingreso. Con una que no
 * puede abrir, quien ya entró se quedaría en la pantalla de ingreso.
 */
export function rutaInterna(volver: string | null | undefined): string {
  return typeof volver === 'string' && esInterna(volver) ? volver : '/inicio';
}

function esInterna(volver: string): boolean {
  // Un paréntesis abre otra salida del router («/horario(aux:x)»): la app no tiene ninguna.
  if (!/^\/(?![/\\])/.test(volver) || /^[^?#]*[()]/.test(volver)) return false;
  try {
    // Se mira la ruta ya leída: «/%69ngreso» también es el ingreso.
    return rutas.parse(volver).root.children['primary']?.segments[0]?.path !== 'ingreso';
  } catch {
    return false; // «/%»
  }
}
