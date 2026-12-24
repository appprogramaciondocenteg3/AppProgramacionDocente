import { registerLocaleData } from '@angular/common';
import { provideHttpClient, withInterceptors } from '@angular/common/http';
import localeEsCl from '@angular/common/locales/es-CL';
import { ApplicationConfig, LOCALE_ID, provideBrowserGlobalErrorListeners } from '@angular/core';
import { provideRouter, withComponentInputBinding } from '@angular/router';
import { routes } from './app.routes';
import { escenarioInterceptor } from './escenario/interceptors/escenario.interceptor';
import { sesionInterceptor } from './shared/interceptors/sesion.interceptor';

registerLocaleData(localeEsCl);

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideHttpClient(withInterceptors([sesionInterceptor, escenarioInterceptor])),
    provideRouter(routes, withComponentInputBinding()), // ?escenario= llega como input
    { provide: LOCALE_ID, useValue: 'es-CL' }, // coma decimal
  ],
};
