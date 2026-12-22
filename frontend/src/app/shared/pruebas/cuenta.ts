import { inject, provideEnvironmentInitializer } from '@angular/core';
import { Sesion } from '../interfaces/sesion';
import { SesionService } from '../services/sesion.service';

/** Una sesión inventada, como la de `GET /sesion`. Solo para las pruebas. */
export function sesionDe(tipo: Sesion['tipo'], cambios: Partial<Sesion> = {}): Sesion {
  const editar = tipo === 'administrador';
  return {
    correo: `${tipo}@ejemplo.invalid`,
    tipo,
    debeCambiarContrasena: false,
    permisos: { editar, administrarCuentas: editar, usarConsultas: editar },
    ...cambios,
  };
}

/** Para los `providers` de una prueba: ya entró alguien con ese tipo de cuenta. */
export const conCuenta = (tipo: Sesion['tipo'], cambios?: Partial<Sesion>) =>
  provideEnvironmentInitializer(() => inject(SesionService).actual.set(sesionDe(tipo, cambios)));
