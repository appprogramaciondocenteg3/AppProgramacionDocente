# Vistas de la semana y paneles plegables

## Encargo
- Funcionalidad y responsable: la barra de la semana del mockup V4 (Compacta | Detallada, «+N más», ficha rápida, plegar los paneles y «Ampliar»). Samuel Astudillo, con Claude.
- Sesión: 16c3 (`docs/sesiones/16c3.md`). Tipo: interfaz.
- Usuario, situación y decisión: la coordinación mira la semana de uno o varios semestres y quiere verla entera, o con más datos de cada clase, para decidir qué clase revisar.
- Estado: plan aprobado por el equipo (2026-12-16). No necesita a Ignacio: no cambia ninguna regla. Lo marcado [PROP] es propuesta.

## Comportamiento actual y cambio solicitado
- [OBS] La app de Sheets no tiene estas opciones: `pintarGrilla` (PF_App.html:1446) muestra siempre todas las clases de cada bloque. Vienen del V4 (decisión del equipo, ARQUITECTURA A13).
- **Se conserva:** qué clases se ven (filtros de la 16c), las cifras, los choques, los textos, el detalle y lo que pasa bajo 1280 px.
- **Cambia:** cómo se muestra la semana y cuánto lugar ocupa.
- **Fuera:** filtros nuevos, panel de diagnóstico (16c2), mover (16d), arrastrar y soltar.

## Datos e interfaces
Solo `frontend/`. No hay pedidos nuevos a la API ni cifras nuevas. Todo lo que se muestra ya viene en `GET /escenarios/{id}`.

| Pieza | Archivo |
|---|---|
| Estado: vista, paneles, ampliada | `horario/services/vista.service.ts`, provisto en `HorarioPage` |
| Barra de la semana | `horario/components/barra-semana/` |
| Las dos vistas, «+N más» y la ficha rápida | `horario/components/semana/` |
| Columnas, «Ampliar» y Esc | `horario/pages/horario-page/` |
| Ocultar la cabecera | `src/styles.css` |
| Capacidad de la sala de una clase (`capacidadSala`) | `horario/utils/bloques.ts`; la usan la semana y el detalle |

## Funciones antiguas que cubre
Ninguna. `INVENTARIO.md` no cambia.

## Reglas y decisiones abiertas
**Obligatorias** (de la ficha y de `frontend/CLAUDE.md`): toda clase se alcanza con el teclado; la ficha rápida no lleva datos que solo estén ahí; bajo 1280 px los paneles siguen como los dejó la 16c; textos importados, solo con interpolación; ningún control que no haga nada.

**Propuestas [PROP]:**
- **Al abrir,** Compacta, con los dos paneles a la vista, como el V4. La elección dura lo que la visita a la página: se conserva al cambiar los filtros, al cargar de nuevo y al pasar a otro escenario.
- **Compacta:** hasta 3 clases por bloque, como el V4. Con más, «+N más» abre las demás y «Ver menos» las cierra. Al abrir, el foco pasa a la primera que aparece: están antes del botón, y quien avanza con Tab se las saltaría. Las cifras del bloque cuentan también las escondidas.
- **Detallada:** nombre y profesor en su propia línea, sin cortar textos (el V4 los corta) ni «+N más». Una clase sin profesor en la planilla no dice nada, igual que en el resto de la semana.
- **Clase elegida:** si queda entre las escondidas, al elegirla o al cambiar los filtros, su bloque se abre solo.
- **Ficha rápida:** nombre, actividad y profesor, sala y capacidad. Solo en Compacta. Sale al costado de la clase, para no tapar las del mismo bloque. Espera 350 ms con el puntero; con el teclado sale de inmediato. Esc la cierra.
- **Lector de pantalla:** cada clase dice también su profesor, en las dos vistas, como el V4.
- **Celular y pantalla táctil:** no hay ficha rápida, así que el nombre se ve siempre, también en Compacta (decisión de la 16c). El V4 no lo muestra.
- **Paneles:** los botones «Filtros» y «Panel» salen desde 1280 px y no mientras está ampliada. Elegir una clase vuelve a mostrar el panel derecho y sale de «Ampliar», como el V4: si no, el detalle y el foco quedarían ocultos.
- **«Ampliar»:** desde 1280 px. Oculta la cabecera y los dos paneles; queda la franja de cifras, como en el V4. Esc sale primero de ahí y, si se pulsa otra vez, cierra el detalle. Si el horario no se puede mostrar (por ejemplo, falla «Cargar de nuevo»), la cabecera vuelve, porque el botón «Salir» está en la barra de la semana.

Preguntas nuevas: ninguna.

## Criterios de aceptación
1. Dado un escenario abierto, entonces la semana está en Compacta; cuando se elige Detallada, cada clase muestra además el nombre de su asignatura y su profesor, y sigue así al cambiar los filtros y al cargar de nuevo.
2. Dado un bloque con 5 clases en Compacta, entonces se ven 3 y «+2 más»; cuando se pulsa, se ven las 5 y el foco está en la cuarta. En Detallada se ven las 5 sin ningún botón.
3. Dado un bloque con 3 clases, entonces no hay botón «más».
4. **Caso límite:** dada una clase elegida que queda entre las escondidas al marcar otras asignaturas, entonces su bloque se abre.
5. Dado el puntero o el foco sobre una clase en Compacta, entonces sale su ficha rápida, dentro de la ventana; Esc la cierra.
6. Dado un ancho de 1280 px o más, cuando se pliega un panel, entonces la semana ocupa su lugar; cuando se elige una clase con el panel derecho plegado o con la semana ampliada, entonces se ve su detalle.
7. Dada la semana ampliada con una clase elegida, cuando se pulsa Esc, entonces vuelven la cabecera y los paneles con el detalle abierto; otro Esc lo cierra.
8. Dado un semestre elegido, entonces los siete bloques se ven sin desplazarse a 1440×900 y a 1366×768.
9. Dado cualquier ancho entre 360 y 1440 px, entonces no hay desplazamiento lateral, y todo texto tiene un contraste de 4,5 o más.
10. Ninguna de estas opciones vuelve a pedir los choques.

## Verificación de punta a punta
1. Con `ESCENARIOS_DIR` en una carpeta fuera del repositorio, levantar el backend y `npm start`. Importar `fixtures/importacion-a/planilla.xlsx`, «Ver la semana» y «Generar predicción».
2. A 1440×900, 1366×768 y 390×844: pasar por Compacta, Detallada, cada panel plegado y «Ampliar», y comparar con `docs/mockup/index.html`.
3. Repetir solo con el teclado.

## Entrega
2026-12-16, rama `sesion-16c3-vistas-semana`, sobre `main` en `13a1b95`. Windows 11, Chrome, Node 26. Solo cambian `frontend/` y documentos.

- **Pruebas:** 255 en verde (236 antes), 19 nuevas en `vistas-semana.spec.ts`. De las anteriores cambió una, la del texto del botón de una clase (`lista-detalle.spec.ts`), porque ahora dice también el profesor. De 17 errores puestos a propósito, las pruebas detectan los 17; uno no se detectaba y se completó su prueba.
- **Compilación:** `npm run build` sin avisos, Prettier bien y el control de `innerHTML` sin nada. `semana.css` queda justo bajo los 4 kB en que el build avisa.

| Criterio | Resultado (Chrome sin ventana, backend real) |
|---|---|
| 1 a 4 y 10 | Con pruebas, y en el recorrido con `fixtures/importacion-a` |
| 5. Ficha rápida | Dentro de la ventana en todas las clases a 1920, 1440, 1366, 1280, 1279, 1000 y 701 px, y sin desborde lateral |
| 6 y 7. Paneles, «Ampliar» y Esc | Bien con puntero y con teclado. Al salir de la página ampliada, la cabecera vuelve |
| 8. Siete bloques con un semestre | Terminan en 853 de 900 px (1440×900) y en 721 de 768 (1366×768) |
| 9. Desborde y contraste | Sin desborde entre 360 y 1920 px. Contraste mínimo de 4,91 |

- **Todas las asignaturas en Compacta:** caben a 1440×900. A 1366×768 la semana termina en 795 y la página baja (788 antes: la barra es más alta que la línea que reemplaza). Con «Ampliar», o con un panel plegado, caben. El V4 hace lo mismo a ese tamaño.
- **Detallada** crece lo que necesite y la página baja, como en el V4. A 1366×768 pasa también con un semestre (753).
- **Teclado:** recorrido completo desde importar, sin puntero: las 17 clases se alcanzan, con «+N más» abierto desde el teclado, y el foco se ve siempre.
- **«+N más»:** ningún bloque de `fixtures/importacion-a` tiene más de 3 clases. En el navegador se probó con una planilla inventada y temporal, que agrega dos clases a Martes 3 - 4; no está en el repositorio.
- **Capturas** en `capturas/`, la app a la izquierda y el V4 a la derecha: `<ancho>-compacta`, `-detallada`, `-mas-cerrado` y `-mas-abierto` a 1440, 1366 y 390 px, y `-ficha`, `-sin-paneles` y `-ampliada` a 1440 y 1366. Las de 390 px son de la página entera. El V4 tiene sus propios datos inventados: se compara el diseño, no las cifras.

**Diferencias con el V4 que quedan:** el nombre se ve en el celular también en Compacta; Detallada no corta los textos; la ficha no trae la matrícula estimada («Est.»), que la API no entrega por clase; «Filtros» y «Panel» no salen mientras está ampliada, porque ahí no harían nada.

**Sin comprobar:** Firefox, Safari, un celular real, un lector de pantalla real y la planilla real. Si la ventana se achica bajo 1280 px mientras está ampliada, la cabecera vuelve, pero el primer Esc solo sale de «Ampliar».

## Revisión
2026-12-16, Samuel Astudillo, con Claude, en otro chat. Se miró el cambio, el V4 y el criterio de cierre de la ficha. Cumple el cierre, con una corrección.

| Id | Hallazgo | Qué se hizo |
|---|---|---|
| R1 | Con la clase elegida tras «Ver menos», al cerrar su detalle el foco saltaba al título de la página, lejos de donde se estaba | Corregido: va al «+N más» de ese bloque (`Semana.enfocar`), con una prueba nueva |
| R2 | Ninguna prueba nota si `styles.css` deja de ocultar la cabecera en «Ampliar»: las pruebas solo miran la clase `ampliada` | Sin cambios: se comprobó en el navegador. Quien toque esa regla tiene que mirarla ahí |
| R3 | Si la ventana baja de 1280 px mientras está ampliada, el primer Esc parece no hacer nada | Sin cambios: ya estaba en «Sin comprobar» |

- **Pruebas:** 256 en verde (255 y la de R1), `npm run build` sin avisos, Prettier y `tools/revisar_documentos.py`. De 10 errores puestos a propósito por la revisión, las pruebas detectan 9; el otro es R2.
- **Navegador** (el integrado de la app de Claude, con el backend): con un semestre, los siete bloques terminan en 853 de 900 px y en 721 de 768, como dice «Entrega». Plegar, «Ampliar», Esc y «+N más» funcionan, también con el teclado. Sin desborde lateral a 375, 1000, 1366 y 1440 px.
- **Ficha rápida:** con una planilla inventada y temporal, con cuatro clases en el último bloque del viernes y un profesor de nombre muy largo, ninguna ficha sale de la ventana a 1366×768.
- **V4:** las capturas de la ficha rápida y de Detallada calzan; las diferencias son las que dice «Entrega», y que Detallada no tiene «+N más», como pide la ficha de la sesión.
- **Sin comprobar:** R1 se probó con pruebas, no en el navegador. El contraste no se volvió a medir. Siguen pendientes Firefox, Safari, un celular real, un lector de pantalla real y la planilla real.
