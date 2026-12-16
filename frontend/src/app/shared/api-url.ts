import { InjectionToken } from '@angular/core';
import { environment } from '../../environments/environment';

/** Dirección base de la API, sin barra final. Cambia por entorno en `src/environments/`. */
export const API_URL = new InjectionToken<string>('API_URL', {
  providedIn: 'root',
  factory: () => environment.apiUrl,
});
