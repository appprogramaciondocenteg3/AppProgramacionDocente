# Despliegue en servidor-ignacio

La app completa (interfaz y API) corre en **un solo proceso** en `127.0.0.1:8080` del servidor, y un
túnel de Cloudflare le da una URL pública (`https://….trycloudflare.com`). Cada 12 horas trae lo
nuevo de la rama `main` de GitHub y se reinicia; también se puede actualizar en el momento.
Por qué así: el PDF de Ignacio «Cómo publicar una página web desde servidor-ignacio» (9-12-2026,
lo tiene el equipo) y `specs/despliegue/SPEC.md`.

| Qué | Cómo |
|---|---|
| Ver la URL y si todo está en pie | `deploy/estado.sh` |
| Actualizar **ahora** (sin esperar las 12 h) | `deploy/actualizar.sh` |
| Reinstalar y reiniciar aunque no haya nada nuevo | `deploy/actualizar.sh --forzar` |
| Apagar la app y el túnel | `deploy/detener.sh` (cron los levanta en 10 min; para que no, `deploy/instalar-cron.sh --quitar`) |
| Crear la primera cuenta de administrador, o recuperar el acceso | `deploy/cuenta-admin.sh` (en una terminal del servidor) |
| Designar al administrador principal, que ve todas las consultas guardadas y da acceso a ellas | `deploy/cuenta-admin.sh principal` (en una terminal del servidor) |
| Respaldar **ahora** los escenarios y las bases | `deploy/respaldar.sh` |
| Comprobar que el último respaldo se puede restaurar | `deploy/respaldar.sh --comprobar` |
| Poner o cambiar la llave de la IA, o su tope de gasto | Ver «La llave de la IA» |
| Ver qué pasó en las actualizaciones | `tail -n 40 ~/programacion-docente-datos/estado/actualizar.log` |
| Ver errores de la app | `tail -n 40 ~/programacion-docente-datos/estado/app.log` |

Todos los comandos se corren desde la carpeta del repositorio en el servidor (`~/AppProgramacionDocente`).

## Qué hace cada cosa

- **Cada 10 minutos y al encender la máquina** (`iniciar.sh`): si la app o el túnel no están
  corriendo, los levanta. Si ya corren, no hace nada.
- **A las 04:17 y a las 16:17** (`actualizar.sh`): si hay commits nuevos en `main`, los trae,
  instala el backend, compila la interfaz y reinicia **solo la app**. El túnel no se toca, así que
  **la URL no cambia** con las actualizaciones.
- **A las 03:47** (`respaldar.sh`): respalda los escenarios y las bases, sin detener la app, y comprueba el
  respaldo. Ver «Respaldos».
- **Si algo sale mal, sigue la versión anterior:** si la compilación falla, la app no se reinicia; si
  la app nueva no arranca, vuelve sola al commit anterior. Queda anotado en `actualizar.log`.
- **La URL cambia** solo si se reinicia la máquina o se cae el túnel. La URL vigente siempre está en
  `deploy/estado.sh` (y en `~/programacion-docente-datos/estado/url.txt`).

## Instalación (una vez)

La cuenta `research` es **compartida** (también corre ahí el proxy de evaluAI, `~/gpt_bots`): no
instales nada con `sudo`, no cambies lo que es de otros y apaga solo lo tuyo.

Necesitas una cuenta en el servidor (la da Ignacio) y entrar por SSH: `ssh <usuario>@<IP del servidor>`
(la IP está en el PDF de Ignacio; los datos de acceso no van al repositorio).

### 1. Revisar lo que hace falta

```bash
git --version && python3 --version && node --version && npm --version && cloudflared --version && crontab -l
```

Se necesita Python 3.12 o más nuevo (con `python3 -m venv`), Node 22 o más nuevo, y `cloudflared`
(ya está instalado). servidor-ignacio trae Node 18: instala el 22 con
[nvm](https://github.com/nvm-sh/nvm), sin permisos de administrador y sin cambiar el Node que usan
los demás en la cuenta (los scripts usan el 22 por su cuenta, `NODE_VERSION` en `config.env`):

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.3/install.sh | bash
```

Cierra la terminal, vuelve a entrar y corre:

```bash
nvm install 22 && nvm alias default system && nvm run 22 --version
```

Debe terminar mostrando `v22.…`. `node --version` sigue diciendo `v18…`, y está bien. Si el
instalador de nvm avisa de módulos globales de `npm` (`mermaid-cli`, `localtunnel`), no los
desinstales: son de otras personas y siguen funcionando con el Node del sistema.

Si `crontab -l` dice «no crontab for…», está bien: significa que cron existe y todavía no tienes
tareas.

Revisa que el puerto esté libre: `ss -tln | grep :8080` no debe mostrar nada (si lo muestra, elige
otro entre 8001 y 9000; **no** uses 5001 ni 8000).

### 2. Dar acceso de lectura al repositorio

> Desde el 2026-12-17 el repositorio es público. La instalación que ya existe usa la *deploy key* de
> este paso y sigue funcionando: no hay que cambiarla. En una instalación nueva, este paso se puede
> saltar y, en el paso 3, clonar con
> `https://github.com/appprogramaciondocenteg3/AppProgramacionDocente.git`.

Con una *deploy key*: una llave SSH que solo sirve para leer este repositorio.

```bash
ssh-keygen -t ed25519 -N "" -C "servidor-ignacio programacion-docente" -f ~/.ssh/programacion_docente
```

```bash
cat ~/.ssh/programacion_docente.pub
```

En GitHub: repositorio → **Settings → Deploy keys → Add deploy key**. Pega la línea, ponle de
título «servidor-ignacio» y deja **sin marcar** «Allow write access».

Después, en el servidor, agrega esto a `~/.ssh/config` (créalo si no existe):

```
Host github-pd
  HostName github.com
  User git
  IdentityFile ~/.ssh/programacion_docente
  IdentitiesOnly yes
```

Si la red no deja salir el puerto 22 hacia GitHub (`ssh -T github-pd` se queda pegado), cambia
`HostName github.com` por `HostName ssh.github.com` y agrega `Port 443`.

### 3. Clonar y configurar

```bash
git clone git@github-pd:appprogramaciondocenteg3/AppProgramacionDocente.git ~/AppProgramacionDocente
```

```bash
cd ~/AppProgramacionDocente && cp deploy/config.env.ejemplo deploy/config.env
```

Si usas otro puerto, cámbialo en `deploy/config.env`.

### 4. Levantar todo y programar las actualizaciones

```bash
deploy/iniciar.sh && deploy/estado.sh
```

La primera vez tarda unos minutos (instala el backend y compila la interfaz). Al final,
`estado.sh` muestra la **URL pública**: ábrela desde cualquier lugar.

```bash
deploy/instalar-cron.sh
```

### 5. Crear la primera cuenta

Nadie entra sin una cuenta, y no hay ninguna por defecto. En una terminal del servidor (por SSH, no por
Remote Control: la contraseña no debe pasar por un chat):

```bash
deploy/cuenta-admin.sh
```

Pide el correo y la contraseña (10 caracteres o más; no se ve al escribirla). Las demás cuentas las crea un
administrador desde la app. El mismo comando sirve si el único administrador olvidó su contraseña.

Con las consultas guardadas (Sesión BD4) hay además un **administrador principal**: ve todas y es el único que
da acceso a otra cuenta. Se designa aquí, una vez; pide solo el correo de una cuenta que ya existe, y si había
otro, lo reemplaza. Mientras no haya ninguno, cada administrador usa sus consultas y nadie comparte.

```bash
deploy/cuenta-admin.sh principal
```

**Una sola vez, en el servidor que ya estaba instalado antes del ingreso:** la actualización que trae el
ingreso levanta la app sin `BD_RUTA`, porque corre con la versión anterior de estos scripts, y todo responde
«falta configurar BD_RUTA». Se arregla con esto, que reinicia solo la app (la URL no cambia), y después se crea la cuenta:

```bash
deploy/actualizar.sh --forzar
```

## La llave de la IA

La pantalla Consultas puede pedirle a Claude un script SQL (Sesión BD5, `specs/historico-ia/SPEC.md`). Necesita
una llave de la **API de Claude**; una suscripción de Claude Code no sirve. Sin ella, todo lo demás funciona.

La pone Ignacio o un integrante **en su propia terminal del servidor, por SSH. No por Remote Control:** la llave
pasaría por un chat. Tampoco va en `deploy/config.env`, en GitHub, en un correo ni en el documento del grupo.

1. En la consola de Anthropic, crea una llave **solo para esta app** (no la de otro proyecto de la máquina) y ponle
   un límite de gasto mensual. Es la barrera que no depende de este servidor.

2. Comprueba que el servidor llega a la API. No usa ninguna llave, y debe mostrar `401`:

   ```bash
   curl -sS -o /dev/null -w '%{http_code}\n' https://api.anthropic.com/v1/models
   ```

   Si se queda pegado o da un error de conexión, el servidor no tiene salida: avisa al equipo antes de seguir.

3. Crea la carpeta. Está fuera del repositorio y fuera de lo que se respalda, para que no haya copias de la llave:

   ```bash
   mkdir -p ~/programacion-docente-datos/llaves && chmod 700 ~/programacion-docente-datos/llaves
   ```

4. Guarda la llave. El comando pide pegarla; no se ve y no queda en el historial de la terminal:

   ```bash
   ( umask 077; read -rsp 'Pega la llave y presiona Enter: ' llave && printf '%s\n' "$llave" > ~/programacion-docente-datos/llaves/claude.txt && echo ' guardada' )
   ```

5. Cierra los permisos y míralos, sin mostrar el contenido. La línea debe empezar con `-rw-------`:

   ```bash
   chmod 600 ~/programacion-docente-datos/llaves/claude.txt && ls -l ~/programacion-docente-datos/llaves/claude.txt
   ```

6. Una sola vez, para que la app reciba la configuración de la IA (la URL no cambia):

   ```bash
   deploy/actualizar.sh --forzar
   ```

- **Cambiar la llave o quitarla:** repite los pasos 4 y 5, o borra el archivo. Vale de inmediato, sin reiniciar.
- **Cambiar el tope** (US$10 al mes): pon `IA_TOPE_USD=20` en `deploy/config.env` y corre `deploy/actualizar.sh --forzar`.
  Con `0` se apaga la IA. El mes se cuenta en UTC. El modelo y sus precios se cambian ahí mismo, juntos.
- **Si la llave queda expuesta:** anúlala en la consola de Anthropic, avísale a Ignacio de inmediato y repite desde el paso 1.
- **La cuenta del servidor es compartida:** `chmod 600` impide que la lean otras cuentas, no quien entra con esta
  misma. Por eso importan la llave propia y su límite de gasto.

## Qué queda permanente

Con el paso 4 queda permanente: se levanta sola si se cae o si se reinicia la máquina, se actualiza cada
12 horas y se respalda cada día.

## Respaldos

**Una sola vez, en el servidor que ya estaba instalado antes de los respaldos:** la tarea diaria se agrega
corriendo de nuevo este script, después de actualizar. No toca las demás tareas:

```bash
deploy/instalar-cron.sh && deploy/respaldar.sh
```

- Quedan en `~/programacion-docente-datos/respaldos`, uno por día, y se borran a los **30 días** (salvo el
  último completo). Se cambia en `deploy/config.env` (`RESPALDOS_DIAS`).
- Cada uno trae todos los escenarios y todas las bases que haya en `BD_RUTA`.
- `deploy/estado.sh` muestra el último y avisa si está atrasado o incompleto. **Nadie recibe un aviso si
  falla:** hay que mirarlo ahí. El registro es `~/programacion-docente-datos/estado/respaldo.log`.
- Tienen datos personales, igual que las bases: no los copies, muestres ni subas. Lo que se borra de la app
  sigue en los respaldos hasta que cumplen su plazo.
- **Están en el mismo disco:** sirven si se borra o se daña un archivo, no si se pierde la máquina.

### Restaurar un respaldo

Lo hace una persona, en una terminal del servidor. Se pierde lo que se hizo después del respaldo, y **vuelven
las cuentas, las contraseñas y las sesiones abiertas de ese día**: una cuenta desactivada después queda otra vez activa.

1. Elige el respaldo y déjalo en una carpeta nueva. Esto no toca los datos en uso. Si termina con `ERROR`, lee
   qué falta antes de seguir: un respaldo `-incompleto` puede no traer una base. **Si dice `0 base(s)` o falta
   `app.db`, no uses su carpeta `bases`:** la app quedaría sin cuentas. Busca un respaldo anterior que la traiga.

   ```bash
   ls -lh ~/programacion-docente-datos/respaldos
   ```

   ```bash
   deploy/respaldar.sh --restaurar ~/programacion-docente-datos/respaldos/<archivo> ~/programacion-docente-datos/restaurado
   ```

2. Quita las tareas de cron, para que no levanten la app a mitad de camino, y detenla (si hay una actualización
   corriendo, `flock` espera a que termine: si no, volvería a levantarla):

   ```bash
   deploy/instalar-cron.sh --quitar && flock ~/programacion-docente-datos/estado/actualizar.lock deploy/detener.sh && deploy/estado.sh
   ```

   Sigue solo si dice `App: CAÍDA`; si no, repite.

3. Cambia las **carpetas enteras**, nunca un archivo suelto: una base restaurada al lado de los `-wal` y
   `-shm` de la anterior se daña. Lo que había queda en `antes-de-restaurar`:

   ```bash
   ( cd ~/programacion-docente-datos && mkdir -m 700 antes-de-restaurar && mv escenarios bases antes-de-restaurar/ && mv restaurado/escenarios restaurado/bases . )
   ```

   Si solo hace falta una de las dos, mueve solo esa. Si dice que `antes-de-restaurar` ya existe, no movió nada:
   es de una restauración anterior; cámbiale el nombre y repite. Si en `deploy/config.env` cambiaste
   `ESCENARIOS_DIR` o `BD_RUTA`, usa esas carpetas.

4. Levanta todo y revisa que los datos estén. La URL cambia, porque `detener.sh` también cierra el túnel:

   ```bash
   deploy/iniciar.sh; deploy/instalar-cron.sh; deploy/estado.sh
   ```

   **Para volver a lo que había**, repite el paso 2, corre esto y después el paso 4 (si moviste solo una
   carpeta, nombra solo esa):

   ```bash
   ( cd ~/programacion-docente-datos && mv escenarios bases restaurado/ && mv antes-de-restaurar/escenarios antes-de-restaurar/bases . )
   ```

5. Cuando esté comprobado, borra `antes-de-restaurar` y `restaurado`: tienen datos reales y nada los borra solo.

## Cuidados

- **Se entra con correo y contraseña** (Sesión 13d, `specs/ingreso/SPEC.md`). Aun así, **no subas la
  planilla real** hasta que `deploy/estado.sh` muestre un respaldo al día: usa solo datos inventados (`fixtures/`).
- **Las cuentas** quedan en `~/programacion-docente-datos/bases/app.db`, con el hash de cada contraseña. No
  copies, muestres ni subas ese archivo.
- **Los escenarios guardados** quedan en `~/programacion-docente-datos/escenarios`, fuera del
  repositorio. Se conservan hasta que un administrador los borre; esa función todavía no existe en la app.
- **Comparte la máquina con otros:** apaga solo lo tuyo (`deploy/detener.sh`). Nunca `pkill
  cloudflared` a secas: cerraría el túnel de evaluAI.
- **No edites código en el servidor:** los cambios van por GitHub. Si el servidor tiene cambios
  propios, `actualizar.sh` se niega a actualizar y lo anota en el registro.
- El túnel rápido de Cloudflare no tiene garantía de servicio. Para una URL fija hace falta un túnel
  con nombre sobre un dominio propio (ver el PDF, «Límites y alternativas»).

## Claude en el servidor

Para pedirle cosas a Claude que corran en el servidor (ver el estado, actualizar ahora, revisar un
error), se instala Claude Code en tu cuenta del servidor y se conecta con **Remote Control**. Así la
sesión aparece en la app de Claude (o en claude.ai/code) y la manejan desde ahí.

1. Instala Claude Code (sin permisos de administrador):

   ```bash
   curl -fsSL https://claude.ai/install.sh | bash
   ```

2. Inicia sesión una vez con la cuenta del equipo: corre `claude` en la carpeta del repositorio y
   sigue el enlace que muestra (lo abres en tu navegador). Sal con `/exit`.

3. Deja Remote Control corriendo aunque cierres la terminal. servidor-ignacio no tiene `tmux` (y
   sin `sudo` no se instala); se usa `screen`, que sí está. Se abre desde `deploy/` para que Claude
   lea siempre `deploy/CLAUDE.md`:

   ```bash
   cd ~/AppProgramacionDocente/deploy && screen -S claude-pd claude remote-control
   ```

   La primera vez pregunta si se activa Remote Control (`y`) y el *spawn mode*: elige **1,
   same-dir**, para que las sesiones trabajen en la carpeta del despliegue (con `worktree`, cada
   sesión tendría una copia aparte y no la app que corre). Cuando diga `✔︎ Connected`, sal sin
   apagarlo: **Control+a**, suelta, y luego **d** (en Mac, Control, no Command). **No uses
   Control+c**: lo apaga.

   - Si screen divide la pantalla en paneles (franjas grises), cierra la ventana de la Terminal: al
     cortarse la conexión, screen se suelta solo y Claude sigue corriendo.
   - Para revisar que siga vivo: `screen -ls` debe mostrar `claude-pd (Detached)`. Si dice
     `(Attached)`, suéltalo con `screen -d claude-pd`. Para volver a verlo: `screen -r claude-pd`.
   - Para abrirlo directo por detrás, sin entrar: `cd ~/AppProgramacionDocente/deploy && screen -dmS claude-pd claude remote-control`.

4. Para que Remote Control vuelva solo si se reinicia la máquina (la app ya vuelve sola con
   `instalar-cron.sh`), agrega esta tarea de cron:

   ```bash
   (crontab -l; echo "@reboot sleep 60 && screen -dmS claude-pd bash -lc 'cd ~/AppProgramacionDocente/deploy && claude remote-control' # claude-remote") | crontab -
   ```

   `crontab -l` debe mostrar cinco líneas: las cuatro de `# programacion-docente` y esta, que termina
   en `# claude-remote`. `instalar-cron.sh` no la toca.

5. En la app de Claude (pestaña **Code**) o en claude.ai/code, al crear una sesión elige el entorno
   **servidor-ignacio** y escríbanle ahí («¿está en pie la página y cuál es la URL?», «actualiza
   ahora», «¿por qué falló la última actualización?»).

Claude en el servidor sigue `deploy/CLAUDE.md`: solo opera el despliegue y no cambia código. Los
cambios al código se siguen haciendo en sesiones como hasta ahora, por GitHub; el servidor los
toma en la siguiente actualización, o cuando se lo pidan.
