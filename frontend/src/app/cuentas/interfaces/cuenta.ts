import { Sesion } from '../../shared/interfaces/sesion';

export type TipoCuenta = Sesion['tipo'];

/** Una cuenta, como la entrega la API (`/cuentas`, specs/ingreso). Nunca trae la contraseña. */
export interface Cuenta {
  id: number;
  correo: string;
  tipo: TipoCuenta;
  activa: boolean;
  /** Entra con la contraseña que le puso un administrador y todavía no elige la suya. */
  debeCambiarContrasena: boolean;
  creada: string;
}

export interface CuentaNueva {
  correo: string;
  tipo: TipoCuenta;
  contrasena: string;
}

/** Lo que se cambia de una cuenta: una cosa a la vez. */
export type CambioCuenta = { tipo: TipoCuenta } | { activa: boolean };
