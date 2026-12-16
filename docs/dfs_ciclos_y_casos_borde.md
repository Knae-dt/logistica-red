# DFS: decisión sobre ciclos y matriz de casos borde
 
Responsable: Integrante 3 (Emily Morales). Rama: `feature/dfs-datasets`. Hito 1 (Semana 11).
 
Archivos de esta parte: `core/dfs.py`, `gui/paneles/panel_dfs.py`, métodos `traza_dfs` y `resumen_dfs` en `services/red_service.py`, y los datasets de `data/aislado/`, `data/desconexo/` y `data/ciclos/`.
 
## 1. Decisión: cómo se detectan los ciclos
 
**La detección de ciclos se evalúa sobre el grafo dirigido**, porque la red del proyecto es dirigida y ponderada (solo el MST la trata como no dirigida).
 
- Se usa DFS con tres colores: blanco (no descubierto), gris (descubierto y aún abierto, está en la pila) y negro (finalizado).
- Si desde un nodo gris se encuentra una arista hacia otro nodo gris, esa arista es de retroceso y existe un ciclo.
- Solo se consideran aristas activas (`activa = true`).
 
**Calle de doble sentido.** Una calle de doble sentido se guarda como dos aristas (`u->v` y `v->u`), y en un grafo dirigido eso ya es un ciclo de longitud 2. Por eso la red `data/base`, que tiene calles de doble sentido, reporta `tiene_ciclos = True`.
 
Para separar ese caso de un ciclo real, `tiene_ciclos(grafo, ignorar_doble_sentido=True)` no cuenta como ciclo la vuelta inmediata al padre.
 
| Dataset | `tiene_ciclos` (por defecto) | `tiene_ciclos(ignorar_doble_sentido=True)` |
|---|---|---|
| `data/base` | True | False |
| `data/aislado` | False | False |
| `data/desconexo` | False | False |
| `data/ciclos` | True | True |
 
**Valor usado por la aplicación:** el valor por defecto (`ignorar_doble_sentido=False`). Si el grupo decide lo contrario, el cambio es una sola línea en `RedService.dfs`.
 
## 2. Contrato de `core/dfs.py`
 
| Función | Devuelve |
|---|---|
| `dfs(grafo, origen)` | `{nodo: orden_de_visita}` de los nodos alcanzables desde el origen |
| `conectividad(grafo, origen)` | `{'alcanzables': [...], 'aislados': [...], 'componentes': [[...], ...]}` |
| `tiene_ciclos(grafo, ignorar_doble_sentido=False)` | `True` si hay un ciclo dirigido |
| `traza_dfs(grafo, origen)` | Filas `(Tiempo, Descubrimiento, Finalizado, Padres, Pila, Vecinos)` |
| `resumen_dfs(grafo, origen)` | Filas `(Vértice, Padre, desc., Final, d/f)` ordenadas por vértice |
 
Definiciones usadas en `conectividad`:
 
- **Alcanzables:** nodos que el DFS visita desde el origen, siguiendo el sentido de las aristas activas.
- **Aislados:** nodos sin ninguna arista activa, ni de entrada ni de salida.
- **Componentes:** componentes débilmente conexas (se ignora el sentido de las aristas).
 
Reglas de implementación:
 
- Pila explícita (sin recursión), así que no hay límite de profundidad.
- Los vecinos se recorren en orden alfabético, igual que el BFS, para que el resultado sea reproducible.
- Solo se usan aristas activas: `grafo.vecinos(u, solo_activas=True)`.
- No se usa ninguna librería de grafos.
 
## 3. Complejidad
 
| Función | Tiempo | Espacio |
|---|---|---|
| `dfs`, `resumen_dfs` | O(\|V\| + \|E\|) (más ordenar los vecinos: O(\|E\| log grado)) | O(\|V\|) |
| `conectividad` | O(\|V\| + \|E\|) | O(\|V\| + \|E\|) |
| `tiene_ciclos` | O(\|V\| + \|E\|) | O(\|V\|) |
| `traza_dfs` | O(\|V\| · profundidad) por escribir la pila en cada fila | O(\|V\| · profundidad) |
 
La tabla paso a paso (`traza_dfs`) es didáctica y está pensada para redes pequeñas. `dfs()` no la construye, así que sigue siendo lineal en redes grandes.
 
## 4. Datasets de casos borde
 
Todos usan el formato de `data/base`: `nodos.csv` (`id_nodo,nombre,tipo`) y `aristas.csv` (`origen,destino,costo_distancia,capacidad_max,activa`).
 
| Carpeta | Nodos | Aristas | Qué prueba | Resultado verificado |
|---|---|---|---|---|
| `data/base` | 7 | 10 | Red de ejemplo, con una arista inactiva (`P01->P02`) | Desde `B01` alcanza los 7 nodos, 1 componente |
| `data/aislado` | 6 | 4 | Un nodo sin aristas (`P03`) | Desde `P03`: solo `P03`, aislados `['P03']`, 2 componentes |
| `data/desconexo` | 8 | 6 | Dos zonas sin conexión (Norte y Sur) | Desde `B01`: 4 alcanzables, 2 componentes, `B02` no alcanzable |
| `data/ciclos` | 6 | 6 | Ciclo dirigido `C01 -> C02 -> C03 -> C01` | Desde `B01`: 6 alcanzables, `tiene_ciclos = True` |
 
## 5. Matriz de verificación de casos borde
 
| # | Caso | Cómo se probó | Resultado esperado | Resultado obtenido |
|---|---|---|---|---|
| 1 | Grafo vacío (CSV solo con encabezado) | `cargar_carpeta` | Error controlado | `ErrorCarga`: "nodos.csv: no contiene nodos". No se cae |
| 2 | Grafo vacío en el núcleo | `dfs(Grafo(), 'A')` | Error controlado | `NodoInexistenteError`. `tiene_ciclos` devuelve `False` |
| 3 | Un solo nodo | CSV con un nodo | Recorre solo ese nodo | `{'A': 1}`, aislado, 1 componente, sin ciclos |
| 4 | Origen inexistente | `RedService.dfs('ZZ9')` | Error controlado | `NodoInexistenteError`: "El nodo 'ZZ9' no existe en la red" |
| 5 | Destino sin ruta posible | `data/desconexo`, origen `B01` | `B02` no aparece como alcanzable | Alcanzables: `B01, C01, P01, P02` |
| 6 | Nodo aislado como origen | `data/aislado`, origen `P03` | Recorre solo el origen | `{'P03': 1}`, tabla de 2 filas |
| 7 | Grafo desconexo | `data/desconexo` | Detecta 2 componentes | 2 componentes de 4 nodos |
| 8 | Todas las aristas inactivas | `data/base` con todas desactivadas | Solo se visita el origen | `{'B01': 1}`, todos los nodos aislados, sin ciclos |
| 9 | CSV sin una columna requerida | `nodos.csv` sin `tipo` | Error controlado | `ErrorCarga`: "faltan las columnas tipo" |
| 10 | Costo no numérico | `costo_distancia = abc` | Error controlado | `ErrorCarga`: "debe ser un número (se leyó 'abc')", con la línea |
| 11 | Costo negativo | `costo_distancia = -5` | Error controlado | `ErrorCarga`: "debe ser un número no negativo" |
| 12 | Valor inválido en `activa` | `activa = quizas` | Error controlado | `ErrorCarga`: "debe ser true/false" |
| 13 | Carpeta sin archivos de red | `cargar_carpeta` en carpeta vacía | Error controlado | `ErrorCarga`: no hay `nodos.csv` ni `red.json` |
| 14 | Arista duplicada | `A,B` dos veces | Error controlado | `ErrorCarga`: "La arista A->B ya existe" |
| 15 | Nodo duplicado | Mismo `id_nodo` dos veces | Error controlado | `ErrorCarga`: "El nodo 'A' ya existe" |
| 16 | Arista hacia un nodo inexistente | Destino `Q` sin definir | Error controlado | `ErrorCarga`: "el nodo 'Q' no está definido en los nodos" |
| 17 | Arista de un nodo hacia sí mismo | `A,A` | Error controlado | `ErrorCarga`: "Arista de 'A' hacia sí mismo no permitida" |
| 18 | Red grande lineal (peor caso de profundidad) | 20 000 nodos en cadena | Sin error de recursión y rápido | 20 000 visitados en 0,06 s |
| 19 | Red grande aleatoria | 1 000 nodos y 5 000 aristas | Termina y detecta ciclos | 997 alcanzables, `tiene_ciclos = True`, 0,02 s |
 
En la interfaz, los errores de carga y de nodo inexistente se muestran con `QMessageBox` y la aplicación sigue funcionando.
 
## 6. Cómo reproducir
 
Todo desde la raíz del proyecto:
 
```powershell
python -c "from services.red_service import RedService; s=RedService(); print(s.cargar_carpeta('data/aislado')); print(s.dfs('P03'))"
python -c "from services.red_service import RedService; s=RedService(); s.cargar_carpeta('data/desconexo'); print(s.dfs('B01'))"
python -c "from services.red_service import RedService; s=RedService(); s.cargar_carpeta('data/ciclos'); print(s.dfs('B01'))"
```
 
Prueba de red grande:
 
```powershell
python -c "import time; from core.grafo import Grafo; from core.dfs import dfs; g=Grafo(); n=20000; [g.agregar_nodo(f'N{i}','n','t') for i in range(n)]; [g.agregar_arista(f'N{i}',f'N{i+1}',1,1) for i in range(n-1)]; t=time.time(); print(len(dfs(g,'N0')), round(time.time()-t,2))"
```
 
En la interfaz: pestaña Carga, cargar la red, pestaña DFS, elegir el origen y pulsar "Ejecutar recorrido DFS".
 