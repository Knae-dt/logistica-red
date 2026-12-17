# Optimizador de Red Logística y Distribución Urbana

Proyecto Integrador de **Estructura de Datos y Algoritmos II** (ICCD442) · Escuela Politécnica Nacional, Facultad de Ingeniería de Sistemas · Periodo 2026-B.

Aplicación de escritorio (Python + PySide6) que modela una red de bodegas, centros de distribución y puntos de entrega como un **grafo dirigido y ponderado** (costo/distancia y capacidad por arista). Todos los algoritmos y estructuras de datos son **propios**: no se usa NetworkX, JGraphT ni librerías similares.

## Integrantes

| Integrante | Nombre | Aporte principal (Hito 1) |
|---|---|---|
| 1 | Karen Tapia | Clase `Grafo` (lista de adyacencia) y cargador CSV/JSON |
| 2 | Daniel Tixicuro | Matriz de adyacencia y BFS |
| 3 | Emily Morales | DFS, detección de ciclos y datasets de casos borde |
| 4 | Isaac Sarria | MST (Kruskal y Prim), vista gráfica del grafo e interfaz |

## Estado del proyecto

- [x] **Hito 1 · Núcleo de grafos (Semana 11):** carga de CSV/JSON, lista y matriz de adyacencia, BFS, DFS y MST con casos borde.
- [ ] Hito 2 · Rutas y flujo: Dijkstra, Flujo Máximo (Edmonds-Karp) y simulación de cierre vial.
- [ ] Hito 3 · Entrega final: mochila voraz vs. exacta, benchmarking e informe técnico.

## Funcionalidades

- **Carga de la red** desde `nodos.csv` + `aristas.csv` o desde un archivo `.json`, con validación y mensajes de error claros. Muestra un resumen con tarjetas (nodos, aristas totales y activas, bodegas, centros y puntos de entrega).
- **Estructuras de datos propias:** lista de adyacencia (estructura principal) y matriz de adyacencia (estructura de contraste), ambas visibles en la aplicación.
- **BFS:** ruta con el menor número de paradas entre dos nodos, con tabla paso a paso (nodo que sale, acción sobre vecinos y cola FIFO).
- **DFS:** conectividad desde un origen, nodos aislados, componentes y detección de ciclos, con tiempos de descubrimiento/finalización y tabla paso a paso.
- **MST (red troncal):** Kruskal y Prim sobre la red tratada como **no dirigida**, con:
  - tabla de Kruskal (Paso, Arista, Peso) y de Prim (Paso, Vértice, Arista), con la sumatoria al final;
  - matriz de adyacencia con pesos y lista de adyacencia, con las aristas del árbol resaltadas;
  - reproducción paso a paso (Reiniciar, Anterior, Siguiente, Reproducir, Ver completo);
  - opción de calcular solo sobre bodegas y centros (red troncal) o sobre todos los nodos;
  - aviso cuando la red es dirigida y comprobación de que Kruskal y Prim dan el mismo costo.
- **Estadísticas de la red:** grados, densidad e histograma.
- **Vista gráfica interactiva del grafo:** zoom con la rueda, arrastre de la vista y de los nodos, selector de modo de aristas (Automático, Dirigido, No dirigido), costos y capacidades opcionales, resaltado de rutas, recorridos BFS/DFS y MST, y exportación a PNG.
- **Casos borde:** nodos aislados, grafos desconexos (el MST devuelve un bosque), ausencia de ruta, origen inexistente y grafo vacío, sin que la aplicación se caiga.

## Cómo ejecutar

Requiere Python 3.10 o superior.

```bash
# 1. Crear y activar el entorno virtual
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar la aplicación
python main.py
```

En WSL se necesita WSLg (Windows 11) para abrir la ventana gráfica.

### Uso rápido

1. En la pestaña **Carga** pulsa *Cargar red de ejemplo (data/base)*, o elige tus propios archivos CSV/JSON.
2. Ejecuta **BFS**, **DFS** o **MST** desde sus pestañas; el grafo de la derecha se pinta junto con la tabla.
3. En BFS, DFS y MST usa *Siguiente* / *Reproducir* para ver el algoritmo paso a paso.

### Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest -q
```

En un equipo sin pantalla: `QT_QPA_PLATFORM=offscreen python -m pytest -q`.

## Formato de los datos de entrada

**`nodos.csv`**

| Campo | Descripción |
|---|---|
| `id_nodo` | Identificador (por ejemplo `B01`) |
| `nombre` | Nombre descriptivo |
| `tipo` | `bodega`, `centro` o `punto_entrega` |
| `x`, `y` | Opcionales. Si faltan, la aplicación calcula las posiciones |

**`aristas.csv`**

| Campo | Descripción |
|---|---|
| `origen`, `destino` | Ids de nodos existentes |
| `costo_distancia` | Costo o distancia (numérico) |
| `capacidad_max` | Capacidad máxima del tramo (numérico) |
| `activa` | `true` / `false`; solo las aristas activas participan en los algoritmos |

**`red.json`** usa las mismas claves: un objeto con la lista `nodos` y la lista `aristas`.

Una calle de doble sentido se escribe como dos aristas (`u,v` y `v,u`).

## Datasets incluidos (`data/`)

| Carpeta | Para qué sirve |
|---|---|
| `base` | Red de ejemplo con 7 nodos y calles de doble sentido. MST: **61.3** con todos los nodos y **44.5** con la red troncal (bodegas y centros). Incluye `aristas_no_dirigida.csv`, una versión completamente no dirigida |
| `aislado` | Red con nodos sin ninguna arista activa |
| `desconexo` | Dos componentes separadas (el MST devuelve un bosque) |
| `ciclos` | Red con un ciclo dirigido entre centros |

## Arquitectura

La lógica algorítmica está separada de la interfaz:

```
core/        Lógica pura, sin dependencias de Qt
services/    RedService: único punto de acceso de la GUI al núcleo
gui/         Interfaz PySide6 (paneles, vista del grafo, estilos)
data/        Datasets de prueba
docs/        Decisiones de diseño y casos borde
tests/       Pruebas unitarias (pytest)
```

```
core/
  grafo.py          Grafo dirigido con lista de adyacencia propia
  cargador.py       Lectura y validación de CSV/JSON
  errores.py        Excepciones del dominio
  matriz.py         Matriz de adyacencia
  bfs.py  dfs.py    Recorridos y trazas
  mst.py            Kruskal, Prim, Union-Find y trazas
  pasos.py          Estados paso a paso de BFS/DFS para la reproducción
  layout.py         Posicionamiento de nodos (Fruchterman-Reingold propio)
  estadisticas.py   Grados, densidad e histograma
services/
  red_service.py    Fachada que usan los paneles
gui/
  ventana_principal.py   Ventana, cabecera y pestañas
  vista_grafo.py         Dibujo interactivo del grafo
  estilos.py  estado.py  Estilo global y barra de estado
  paneles/               Carga, BFS, DFS, MST y Estadísticas
```

Reglas de la arquitectura: `core/` no importa Qt, y la GUI solo habla con `services/red_service.py`.

## Decisiones de diseño

- **Ciclos (DFS):** se detectan sobre el grafo **dirigido** con tres colores. Una calle de doble sentido cuenta como ciclo de longitud 2; existe la opción `ignorar_doble_sentido` para separarla de un ciclo real. Detalle en [`docs/dfs_ciclos_y_casos_borde.md`](docs/dfs_ciclos_y_casos_borde.md).
- **MST:** la red se trata como no dirigida. Si existen `u→v` y `v→u`, se usa **una sola arista con el menor costo**. Los empates se resuelven de forma determinista por `(peso, u, v)`. Detalle en [`docs/mst.md`](docs/mst.md).
- **Aristas inactivas:** nunca participan en BFS, DFS ni MST.

## Complejidad

| Algoritmo / estructura | Tiempo | Espacio |
|---|---|---|
| Lista de adyacencia | consulta de vecinos O(grado) | O(\|V\| + \|E\|) |
| Matriz de adyacencia | consulta de una arista O(1) | O(\|V\|²) |
| BFS | O(\|V\| + \|E\|) (más ordenar vecinos) | O(\|V\|) |
| DFS | O(\|V\| + \|E\|) (más ordenar vecinos) | O(\|V\|) |
| Kruskal | O(\|E\| log \|E\|) | O(\|V\| + \|E\|) |
| Prim (con heap) | O(\|E\| log \|V\|) | O(\|V\| + \|E\|) |

Las trazas paso a paso son didácticas, son más costosas que los algoritmos y están pensadas para redes pequeñas; las funciones de cálculo no las construyen.

## Capturas

![Red cargada](docs/img/Carga_RedEjemplo.png)
![BFS](docs/img/BFS_Ejemplo.png)
![DFS](docs/img/DFS_Ejemplo.png)
![Estadísticas](docs/img/Estadistica_Ejemplo.png)

## Uso de herramientas de IA

Se utilizaron asistentes de IA como apoyo para planificar, depurar y generar parte del código y de la documentación. Todo el código fue revisado y probado por el equipo, y el uso de estas herramientas se declara también en el informe técnico.
