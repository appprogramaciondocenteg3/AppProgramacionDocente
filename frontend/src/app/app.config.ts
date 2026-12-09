import { provideHttpClient, withFetch } from '@angular/common/http';
import { ApplicationConfig, provideBrowserGlobalErrorListeners } from '@angular/core';

import { EscenariosPuerto } from './core/puertos/escenarios.puerto';
import { EscenariosHttp } from './infraestructura/http/escenarios-http';

export const appConfig: ApplicationConfig = {
  providers: [
    provideBrowserGlobalErrorListeners(),
    provideHttpClient(withFetch()),
    // El único lugar que conecta el puerto con su adaptador.
    { provide: EscenariosPuerto, useClass: EscenariosHttp },
  ],
};
