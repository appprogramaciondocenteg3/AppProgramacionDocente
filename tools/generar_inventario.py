import re, sys, pathlib
L = pathlib.Path(sys.argv[1])
PLAT = re.compile(r'SpreadsheetApp|CacheService|PropertiesService|LockService|HtmlService|ScriptApp|Utilities\.|\.getRange\(|\.getSheetByName|google\.script|Logger\.|\.toast\(|getUi\(')

def funcs(path, start=1, end=10**9):
    lines = path.read_text(encoding='utf-8').split('\n')
    idx = [(i+1, m.group(1)) for i,l in enumerate(lines) if (m:=re.match(r'^function\s+([A-Za-z0-9_$]+)\s*\(', l))]
    out = []
    for k,(n,name) in enumerate(idx):
        if not (start <= n < end): continue
        nxt = idx[k+1][0] if k+1 < len(idx) else len(lines)+1
        body = '\n'.join(lines[n-1:nxt-1])
        out.append((n, name, bool(PLAT.search(body))))
    return out

MODS = [(16,'PF_Indice'),(613,'PF_Metricas'),(852,'PF_Recursos'),(1098,'PF_Delta'),(1890,'PF_Marcas'),(2124,'PF_Io'),
        (4294,'PF_Mover'),(4653,'PF_Nuevo'),(4874,'PF_Congelar'),(4919,'PF_ResumenHorarios'),(5018,'PF_App (servidor)'),
        (5637,'PF_Tests'),(6480,'PF_Panel.html (cliente del panel)'),(10**9,None)]
FOTO = {'pfCursosPorAlumno_','pfConstruirFotografia_','pfAsignarAlumno_','pfBacktrack_','pfBusquedaLocal_','pfRandom_','pfMascara_'}
DIAG = re.compile(r'Combinac|Reparto|RevisarHoras|ChoquesPrincipales|Horas|Diagnostico|Peores|Conflictivos', re.I)
DEST_POR_MOD = {
 'PF_Indice':'backend/motor/catalogo.py','PF_Metricas':'backend/motor/metricas.py','PF_Recursos':'backend/motor/recursos.py',
 'PF_Delta':'backend/motor/movimientos.py','PF_Marcas':'backend/motor/diagnosticos.py','PF_Io':'backend/motor/fotografia_io.py',
 'PF_Mover':'backend/motor/cambios.py','PF_Nuevo':'backend/motor/cambios.py','PF_Congelar':'—',
 'PF_ResumenHorarios':'backend/motor/exportar.py','PF_App (servidor)':'backend/app/ (API)','PF_Tests':'backend/tests/',
 'PF_Panel.html (cliente del panel)':'—'}
HANDOFF = {'PF_Indice':'§4.1–4.2, §5.1–5.2','PF_Metricas':'§4.3, §5.3','PF_Recursos':'§4.5','PF_Delta':'§4.6, §4.9, §5.4','PF_Marcas':'§2.2 (C)',
 'PF_Io':'§4.2, §4.4, §4.10','PF_Mover':'§4.6–4.7','PF_Nuevo':'§4.8','PF_Congelar':'§8','PF_ResumenHorarios':'§4.11',
 'PF_App (servidor)':'§4.10, §7.1','PF_Tests':'§11','PF_Panel.html (cliente del panel)':'§2.2 (B)'}

def fila(orig, n, name, mod, dest, hand, estado):
    return f'| `{name}` | {orig}:{n} | {mod} | {dest} | {hand} | {estado} |'

rows = {}
for n,name,plat in funcs(L/'PF_Todo.gs'):
    mod = [m for (s,m),(s2,_) in zip(MODS,MODS[1:]) if s <= n < s2]
    mod = mod[0] if mod else 'PF_Todo (cabecera)'
    dest = DEST_POR_MOD.get(mod,'—'); estado = 'pendiente'
    if mod == 'PF_Indice' and name in FOTO: dest = 'backend/motor/fotografia.py'
    if mod in ('PF_Delta','PF_Io','PF_Marcas') and DIAG.search(name) and not plat: dest = 'backend/motor/diagnosticos.py'
    if mod == 'PF_Io' and not plat and dest.endswith('fotografia_io.py'):
        if re.search(r'Huella|Hash|Origen|RevisarFoto|Meta|Sello', name): dest = 'backend/motor/vigencia.py'
        elif re.search(r'Resumen|Filas', name): dest = 'backend/motor/resumen.py'
        elif re.search(r'Codificar|Decodificar|Fotograf|Estimaci|Replicas|MejoraLocal', name): dest = 'backend/motor/fotografia.py'
        else: dest = 'backend/motor/ (revisar destino)'
    if name in ('pfConfigPorDefecto',): dest = 'backend/motor/config.py'
    if re.search(r'Fmt|Miles', name): dest = 'backend/motor/formato.py'
    if plat: dest, estado = '—', 'no migrar (plataforma Sheets)'
    if mod == 'PF_Congelar': dest, estado = '—', 'no migrar (plataforma Sheets)'
    if mod == 'PF_Tests': estado = 'portar como pruebas'
    if mod.startswith('PF_Panel'): estado = 'decisión pendiente (HANDOFF V-05)'
    if mod == 'PF_Marcas' and not DIAG.search(name) and not plat: estado = 'revisar (marcas en la hoja → capa visual)'
    rows.setdefault(mod, []).append(fila('PF_Todo.gs', n, name, mod, dest, HANDOFF.get(mod,''), estado))

LOGICA_APP = {'choquesDeMalla','choquesDeMallaTodos','chocanEntre','fueraDePlanilla','tipoFuera','sugerenciasSalasPropias',
 'conflictosDeProfesores','clasesMoviblesDeSala','sugerenciasDistribucion','sobrecupoTotal','solicitudesA3','tablaHorarios',
 'semanaComoTabla','moverEnGrilla','celdasCambiadas','marcasA3Cambiadas','horasFaltantes','estimarAgregar','profesoresAsig',
 'conflictosProfesorAsig','grillaConClase','simularCompleto','simularDestino','simularAgregar','repartirDeNuevo','textoChoqueMalla',
 'filasPrediccion','paralelosSinHorario','audienciasTabla','carrerasTabla','codigoTabla'}
app = []
for n,name,plat in funcs(L/'PF_App.html'):
    if name in LOGICA_APP: dest, est = 'backend/motor/ (diagnosticos.py, cambios.py o exportar.py)', 'pendiente'
    else: dest, est = 'frontend/ (componente o servicio de interfaz)', 'pendiente (UI)'
    if plat and name not in LOGICA_APP: est = 'pendiente (UI; reemplazar llamada al servidor por la API)'
    app.append(fila('PF_App.html', n, name, 'PF_App.html (cliente)', dest, '§4.12, §6', est))

OTROS = {
 'Prediccion.gs':('backend/motor/prediccion.py','§2.2 (D), §12','pendiente'),
 'ParametrosPrediccion.gs':('frontend/ (parámetros de la predicción)','§2.2 (D), §12','pendiente (UI)'),
 'evaluar_fo.gs':('backend/motor/fo.py','§4.3, §2.2 (E), V-12','pendiente'),
 'ConfiguracionFO.html':('frontend/ (configuración de la FO)','§2.2 (E)','pendiente (UI)'),
 'copiarCursosAProfes.gs':('backend/ (revisar destino: copia de cursos sobre CursosYProfes importada)','§2.2 (F)','pendiente'),
 'test.gs':('backend/app/ (importación; los datos llegan en un archivo, nunca en el repositorio)','§2.2 (G)','pendiente'),
 'DebugHorario.gs':('—','§2.2 (H)','no migrar (fórmula de la planilla)'),
 'Código.gs':('—','§2.2 (H, I)','no migrar (fórmula de la planilla / interruptor externo)'),
 'menu.gs':('—','§2.2 (C)','no migrar (menús de Sheets)'),
 'Dialogos.gs':('—','—','no migrar (diálogos de Sheets)'),
}
otros = []
for f,(dest,hand,est) in OTROS.items():
    p = L/f
    fs = funcs(p)
    if not fs: otros.append(f'| (archivo completo) | {f} | {f} | {dest} | {hand} | {est} |')
    for n,name,plat in fs: otros.append(fila(f, n, name, f, dest, hand, est))

def cuenta(rs, s): return sum(1 for r in rs if s in r.split('|')[-2])
todas = [r for v in rows.values() for r in v] + app + otros
cab = '| Función antigua | Origen (archivo:línea) | Módulo antiguo | Destino propuesto | HANDOFF | Estado |\n|---|---|---|---|---|---|'
print(f"""# INVENTARIO — funciones del código antiguo y su destino

Lista de control de la migración. Cada fila es una función de `legacy/apps-script-2026-12-07/`.
**Borrador generado automáticamente** el 2026-12-09 con un script que recorre el código: el destino y el estado son
una propuesta inicial que el equipo debe revisar. Nada aquí está confirmado por Ignacio.

## Cómo se usa

- Antes de portar una función: lee su original (archivo:línea), la sección del HANDOFF y esta fila.
- Al terminar, cambia el estado. Una función no está «con paridad» hasta que su prueba compara
  contra los resultados del código antiguo (`tools/paridad/`).
- Si una función se divide, se fusiona o cambia de destino, anótalo en la fila.
- Las tarjetas del tablero (GitHub Projects) son funcionalidades; cada SPEC cita las filas que cubre.

**Estados:** `pendiente` → `portada` → `probada` → `con paridad` · `no migrar (…)` · `decisión pendiente (…)` · `portar como pruebas`

**Cómo se clasificó (heurística):**
- Una función que usa SpreadsheetApp, CacheService, PropertiesService, LockService, HtmlService, `getRange`,
  `google.script` u otras APIs de Apps Script quedó como «no migrar (plataforma Sheets)». Revisa las que mezclan
  lógica con lectura de hojas: la lógica sí se migra (por ejemplo, partes de `pfRegenerarFotografia_` o `pfGuardarTodoApp`).
- En `PF_App.html`, las funciones que calculan algo (diagnósticos, cambios, exportaciones) van al motor; el resto es interfaz.

## Resumen

| | Funciones |
|---|---|
| Total | {len(todas)} |
| Pendiente (motor o API) | {sum(1 for r in todas if r.split('|')[-2].strip()=='pendiente')} |
| Pendiente (interfaz) | {sum(1 for r in todas if 'pendiente (UI' in r.split('|')[-2])} |
| No migrar | {cuenta(todas,'no migrar')} |
| Decisión pendiente | {cuenta(todas,'decisión pendiente')} |
| Portar como pruebas | {cuenta(todas,'portar como pruebas')} |
""")
for mod, rs in rows.items():
    print(f"## PF_Todo.gs › {mod}\n\n{cab}\n" + '\n'.join(rs) + '\n')
print(f"## PF_App.html (cliente de la app)\n\n{cab}\n" + '\n'.join(app) + '\n')
print(f"## Otros archivos\n\n{cab}\n" + '\n'.join(otros))
