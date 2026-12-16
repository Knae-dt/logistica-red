# MST: Kruskal, Prim y decisiones de la red no dirigida

Responsable: Integrante 4 (Isaac Sarria). Hito 2.

Archivos de esta parte: `core/mst.py`, `gui/paneles/panel_mst.py`, los métodos
`mst` y `traza_mst` de `services/red_service.py`, y `tests/test_mst.py`.

## 1. Decisiones de modelado

- **La red se trata como no dirigida para el MST.** El grafo del proyecto es
  dirigido, pero el árbol de expansión mínimo se calcula sobre las calles sin
  importar el sentido de circulación. Solo se usan aristas activas
  (`solo_activas=True`).
- **Calle de doble sentido.** Si existen `u->v` y `v->u`, se colapsan en una
  sola arista no dirigida `{u, v}` con el **menor costo** de los dos sentidos.
  La arista se normaliza con `u < v` y se ordena por `(peso, u, v)` para que
  los empates sean deterministas.
- **Red troncal.** En la interfaz y en `RedService.mst`, la opción
  `solo_troncal=True` (marcada por defecto) considera únicamente nodos de tipo
  `bodega` y `centro`. Con `solo_troncal=False` se usan todos los nodos.
- **Red desconexa.** Kruskal devuelve el bosque de expansión mínimo (una
  componente por bloque) sin fallar. Prim solo cubre la componente del origen;
  los nodos fuera de ella quedan en `nodos_no_alcanzados`. En la GUI se avisa
  con "Bosque de expansión: la red no es conexa".
- **Coincidencia Kruskal/Prim.** `RedService.mst` compara el costo de ambos
  algoritmos con tolerancia `1e-9` y solo calcula `coinciden` cuando la red
  considerada es conexa (un solo componente). Si no es conexa, `coinciden` es
  `None` porque Prim solo recorre una componente.
- **Sin librerías externas de grafos.** Union-Find, montículo (`heapq`) y
  todas las estructuras son propias; `core/` no depende de PySide6 ni de
  matplotlib.

## 2. Contrato de `core/mst.py`

| Función / clase | Resultado |
|---|---|
| `_aristas_no_dirigidas(grafo, nodos=None)` | Lista `(u, v, peso)` normalizada `u < v`, con el menor costo en doble sentido, ordenada por `(peso, u, v)` |
| `ConjuntosDisjuntos(elementos=())` | Union-Find con compresión de caminos y unión por rango (`encontrar`, `unir`) |
| `kruskal(grafo, nodos=None)` | `(aristas, costo_total)`; bosque si la red es desconexa |
| `kruskal_detalle(grafo, nodos=None)` | `{"aristas", "rechazadas", "costo", "componentes", "nodos_aislados"}` |
| `traza_kruskal(grafo, nodos=None)` | Filas `(paso, "u-v", peso)` solo para aristas elegidas y fila final `("Total", "", costo)` |
| `prim(grafo, origen, nodos=None)` | `(aristas, costo)` con `heapq`; solo la componente del origen |
| `traza_prim(grafo, origen, nodos=None)` | Lista de dicts por paso más la fila `"Total"` |

Errores: origen inexistente lanza `NodoInexistenteError`; origen fuera del
conjunto `nodos` lanza `ErrorGrafo`; grafo vacío devuelve `([], 0)`.
Para Kruskal el grafo vacío devuelve `([], 0.0)`.

## 3. Traza didáctica de Prim

Cada dict de `traza_prim` tiene las claves:

`paso`, `vertice`, `candidatas`, `marcadas`, `arista`, `ciclos`, `nota`, `total`.

- En cada paso entra un vértice al árbol (en el paso 1, el origen).
- La columna Vértice muestra primero las aristas nuevas del vértice que entra
  y después las pendientes anteriores en su orden.
- `arista` es la candidata de menor peso, con desempate por `(u, v)`; se
  conserva dentro de `candidatas` de su paso y se elimina de las pendientes.
- Una arista que forma ciclo se **anota** en `ciclos` del paso `k`, aparece
  **marcada** en `marcadas` (y dentro de `candidatas`) en el paso `k+1`, y se
  **elimina** en el paso `k+2`.
- La última fila de paso lleva la nota `— árbol completo` (o
  `Sin más candidatas; no alcanzados: ...` si la red es desconexa); después va
  la fila `Total` con `Σ = ... = costo`.

### Verificación sobre `data/base` (todos los nodos, origen `B01`)

| Paso | Vértice | Candidatas | Arista / Ciclo |
|---|---|---|---|
| 1 | B01 | B01-C01=12.5, B01-C02=18 | B01-C01=12.5 |
| 2 | C01 | C01-P01=6.2, C01-P02=9.8, B01-C02=18 | C01-P01=6.2 |
| 3 | P01 | B01-C02=18, C01-P02=9.8 | C01-P02=9.8 |
| 4 | P02 | P02-C02=7.5, B01-C02=18 | P02-C02=7.5; Ciclo: B01-C02=18 |
| 5 | C02 | C02-P03=11.3, C02-B02=14, ✗B01-C02=18 | C02-P03=11.3 |
| 6 | P03 | C02-B02=14 | C02-B02=14 |
| 7 | B02 | — | — árbol completo |
| Total | | | Σ = 12.5 + 6.2 + 9.8 + 7.5 + 11.3 + 14 = 61.3 |

Kruskal en el mismo grafo elige `C01-P01=6.2`, `C02-P02=7.5`,
`C01-P02=9.8`, `C02-P03=11.3`, `B01-C01=12.5`, `B02-C02=14` (total 61.3) y
rechaza `B01-C02=18` por ciclo. Con solo bodegas y centros (red troncal) el
costo es 44.5.

## 4. Complejidad

| Algoritmo / función | Tiempo | Espacio |
|---|---|---|
| Kruskal (`kruskal`, `kruskal_detalle`) | `O(E log E)` por ordenar aristas; Union-Find casi lineal | `O(V + E)` |
| Prim (`prim` con `heapq`) | `O(E log V)` | `O(V + E)` |
| `traza_kruskal` | `O(E log E)` más la copia de filas | `O(V + E)` |
| `traza_prim` | Didáctica: recorre candidatas por paso, más costosa que `O(E log V)` | `O(V + E)` más el texto de cada paso |

Las trazas están pensadas para redes pequeñas y para explicar el paso a paso;
los algoritmos base (`kruskal` y `prim`) no construyen texto ni marcas HTML.

## 5. Panel de la GUI y vista

- `PanelMst` ofrece selector Kruskal/Prim, origen (habilitado solo con Prim),
  casilla de red troncal marcada por defecto y botón "Calcular MST".
- La tabla de Prim muestra `Paso | Vértice | Arista`: las candidatas en orden
  con formato `u-v = peso`, la elegida en un óvalo verde azulado dibujado por
  el `QStyledItemDelegate` con `QPainter`, y las marcadas en rojo tachadas con
  ✗. La columna Arista muestra la elegida y debajo `Ciclo: ...` si corresponde.
  El fondo es claro, sin filas alternadas, con línea horizontal entre pasos y
  alto ajustado al contenido mediante `QTextDocument`.
- Al hacer clic en una fila se muestra en la vista el estado del árbol hasta
  ese paso; al calcular se limpia el resaltado y se llama a
  `vista.pintar_mst(aristas, rechazadas)` si existe. En el grafo, las aristas
  del MST se resaltan con un trazo verde claro, ancho y semitransparente por
  debajo de la línea negra (contrato para `VistaGrafo`).
- Si no hay red cargada, el panel muestra un `QMessageBox` y no se cae.
