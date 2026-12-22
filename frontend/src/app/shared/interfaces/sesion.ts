/** Quién entró y qué se le ofrece (`GET /sesion`, specs/ingreso). */
export interface Sesion {
  correo: string;
  tipo: 'administrador' | 'lector';
  debeCambiarContrasena: boolean;
  permisos: { editar: boolean; administrarCuentas: boolean; usarConsultas: boolean };
}
