"""Posicionamiento propio de nodos para dibujar la red.

Sin dependencias de Qt ni librerías externas de grafos. Si todos los nodos
traen coordenadas x,y se escalan al área; si no, se usa un layout por tipos,
Fruchterman-Reingold y una cuadrícula para separar componentes desconexas.
"""

import math
import random

_TIPOS_COLUMNA = {"bodega": 0, "centro": 1, "punto_entrega": 2}
_UMBRAL_RAPIDO = 300


def calcular_posiciones(grafo, ancho=1000, alto=700, semilla=42):
    """Devuelve {id_nodo: (x, y)} dentro del área indicada."""
    nodos = grafo.nodos()
    if not nodos:
        return {}

    ancho = max(1.0, float(ancho))
    alto = max(1.0, float(alto))

    info = {n: grafo.info_nodo(n) for n in nodos}
    if all(info[n].get("x") is not None and info[n].get("y") is not None for n in nodos):
        return _escalar_coordenadas(nodos, info, ancho, alto)

    aristas = [(origen, destino) for origen, destino, *_ in grafo.aristas()]
    componentes, aislados = _componentes_debiles(nodos, aristas)
    posiciones = {}
    margen = min(35.0, ancho * 0.08, alto * 0.08)

    if componentes:
        zona_alto = alto - 2 * margen
        if aislados:
            banda = min(100.0, max(65.0, alto * 0.14))
            zona_alto = max(1.0, alto - banda - margen)

        posiciones.update(
            _colocar_componentes(
                componentes,
                aristas,
                info,
                margen,
                margen,
                max(1.0, ancho - 2 * margen),
                zona_alto,
                semilla,
                len(nodos) > _UMBRAL_RAPIDO,
            )
        )
        base_aislados = margen + zona_alto
    else:
        base_aislados = 0.0

    if aislados:
        if componentes:
            y_aislados = base_aislados + (alto - base_aislados) / 2.0
        else:
            y_aislados = alto / 2.0
        margen_x = min(60.0, ancho * 0.12)
        util = max(1.0, ancho - 2 * margen_x)
        for i, nodo in enumerate(aislados):
            x = margen_x + util * (i + 1) / (len(aislados) + 1)
            posiciones[nodo] = (x, y_aislados)

    return posiciones


# ---------- Coordenadas dadas ----------
def _escalar_coordenadas(nodos, info, ancho, alto):
    xs = [float(info[n]["x"]) for n in nodos]
    ys = [float(info[n]["y"]) for n in nodos]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max_x - min_x
    span_y = max_y - min_y

    if span_x == 0 and span_y == 0:
        return {n: (ancho / 2.0, alto / 2.0) for n in nodos}

    margen_x = min(40.0, ancho * 0.1)
    margen_y = min(40.0, alto * 0.1)
    util_x = max(1.0, ancho - 2 * margen_x)
    util_y = max(1.0, alto - 2 * margen_y)

    escalas = []
    if span_x > 0:
        escalas.append(util_x / span_x)
    if span_y > 0:
        escalas.append(util_y / span_y)
    escala = min(escalas)
    centro_x = (min_x + max_x) / 2.0
    centro_y = (min_y + max_y) / 2.0

    return {
        n: (
            ancho / 2.0 + (float(info[n]["x"]) - centro_x) * escala,
            alto / 2.0 + (float(info[n]["y"]) - centro_y) * escala,
        )
        for n in nodos
    }


# ---------- Componentes y colocación ----------
def _componentes_debiles(nodos, aristas):
    """Separa componentes conexas no aisladas y nodos sin aristas."""
    adyacencia = {n: [] for n in nodos}
    for origen, destino in aristas:
        if origen in adyacencia and destino in adyacencia:
            adyacencia[origen].append(destino)
            adyacencia[destino].append(origen)

    vistos = set()
    componentes = []
    aislados = []
    for inicio in nodos:
        if inicio in vistos:
            continue
        pila = [inicio]
        vistos.add(inicio)
        comp = []
        while pila:
            actual = pila.pop()
            comp.append(actual)
            for vecino in adyacencia[actual]:
                if vecino not in vistos:
                    vistos.add(vecino)
                    pila.append(vecino)
        if len(comp) == 1 and not adyacencia[comp[0]]:
            aislados.append(comp[0])
        else:
            componentes.append(sorted(comp))

    componentes.sort(key=lambda c: (-len(c), c[0]))
    aislados.sort()
    return componentes, aislados


def _colocar_componentes(
    componentes,
    aristas,
    info,
    x0,
    y0,
    ancho,
    alto,
    semilla,
    rapido,
):
    total = len(componentes)
    columnas = max(1, int(math.ceil(math.sqrt(total))))
    filas = int(math.ceil(total / columnas))
    separacion = min(
        28.0,
        ancho / max(4.0, columnas * 4.0),
        alto / max(4.0, filas * 4.0),
    )
    ancho_celda = max(1.0, (ancho - separacion * (columnas - 1)) / columnas)
    alto_celda = max(1.0, (alto - separacion * (filas - 1)) / filas)

    rng = random.Random(semilla)
    posiciones = {}
    for indice, comp in enumerate(componentes):
        col = indice % columnas
        fila = indice // columnas
        cx = x0 + col * (ancho_celda + separacion)
        cy = y0 + fila * (alto_celda + separacion)

        if rapido or len(comp) == 1:
            local = _layout_rapido(comp, info, ancho_celda, alto_celda)
        else:
            local = _fruchterman_reingold(
                comp, aristas, info, ancho_celda, alto_celda, rng
            )
        posiciones.update(
            _encajar_en_celda(local, comp, cx, cy, ancho_celda, alto_celda)
        )
    return posiciones


def _indice_tipo(tipo):
    return _TIPOS_COLUMNA.get(str(tipo).lower(), 1)


def _layout_rapido(nodos, info, ancho, alto):
    """Cuadrícula estable por tipo para redes grandes."""
    ordenados = sorted(nodos, key=lambda n: (_indice_tipo(info[n].get("tipo")), n))
    n = len(ordenados)
    if n == 1:
        return {ordenados[0]: (ancho / 2.0, alto / 2.0)}

    aspecto = max(0.25, ancho / max(1.0, alto))
    columnas = max(1, int(math.ceil(math.sqrt(n * aspecto))))
    filas = int(math.ceil(n / columnas))
    margen = min(28.0, ancho * 0.1, alto * 0.1)
    util_x = max(1.0, ancho - 2 * margen)
    util_y = max(1.0, alto - 2 * margen)

    resultado = {}
    for i, nodo in enumerate(ordenados):
        col = i % columnas
        fila = i // columnas
        x = margen + util_x * (col + 0.5) / columnas
        y = margen + util_y * (fila + 0.5) / filas
        resultado[nodo] = (x, y)
    return resultado


def _layout_inicial(nodos, info, ancho, alto, rng):
    """Tres columnas por tipo, con leve dispersión vertical reproducible."""
    por_tipo = {}
    for nodo in sorted(nodos):
        por_tipo.setdefault(_indice_tipo(info[nodo].get("tipo")), []).append(nodo)

    margen = min(60.0, ancho * 0.12, alto * 0.12)
    util_x = max(1.0, ancho - 2 * margen)
    util_y = max(1.0, alto - 2 * margen)
    posiciones = {}
    for tipo, grupo in por_tipo.items():
        x = margen + util_x * (tipo + 0.5) / 3.0
        for i, nodo in enumerate(grupo):
            y = margen + util_y * (i + 1) / (len(grupo) + 1)
            jitter_x = (rng.random() - 0.5) * min(8.0, ancho * 0.01)
            jitter_y = (rng.random() - 0.5) * min(8.0, alto * 0.01)
            posiciones[nodo] = (x + jitter_x, y + jitter_y)
    return posiciones


def _fruchterman_reingold(nodos, aristas, info, ancho, alto, rng):
    n = len(nodos)
    if n <= 1:
        return {nodos[0]: (ancho / 2.0, alto / 2.0)} if nodos else {}

    pos = _layout_inicial(nodos, info, ancho, alto, rng)
    indices = {nodo: i for i, nodo in enumerate(nodos)}
    pares = sorted(
        {
            tuple(sorted((indices[o], indices[d])))
            for o, d in aristas
            if o in indices and d in indices and o != d
        }
    )
    k = math.sqrt(max(1.0, ancho * alto) / n) * 0.8
    temperatura = max(1.0, min(ancho, alto) * 0.18)
    margen = min(30.0, ancho * 0.1, alto * 0.1)

    for _ in range(90):
        desplazamiento = [[0.0, 0.0] for _ in range(n)]
        for i in range(n):
            xi, yi = pos[nodos[i]]
            for j in range(i + 1, n):
                xj, yj = pos[nodos[j]]
                dx, dy = xi - xj, yi - yj
                dist = math.hypot(dx, dy)
                if dist < 1e-6:
                    dx = rng.random() - 0.5
                    dy = rng.random() - 0.5
                    dist = max(1e-6, math.hypot(dx, dy))
                fuerza = (k * k) / dist
                ux, uy = dx / dist, dy / dist
                desplazamiento[i][0] += ux * fuerza
                desplazamiento[i][1] += uy * fuerza
                desplazamiento[j][0] -= ux * fuerza
                desplazamiento[j][1] -= uy * fuerza

        for i, j in pares:
            xi, yi = pos[nodos[i]]
            xj, yj = pos[nodos[j]]
            dx, dy = xi - xj, yi - yj
            dist = math.hypot(dx, dy)
            if dist < 1e-6:
                continue
            fuerza = (dist * dist) / k
            ux, uy = dx / dist, dy / dist
            desplazamiento[i][0] -= ux * fuerza
            desplazamiento[i][1] -= uy * fuerza
            desplazamiento[j][0] += ux * fuerza
            desplazamiento[j][1] += uy * fuerza

        for i, nodo in enumerate(nodos):
            dx, dy = desplazamiento[i]
            norma = math.hypot(dx, dy)
            x, y = pos[nodo]
            if norma > 1e-9:
                paso = min(norma, temperatura) / norma
                x += dx * paso
                y += dy * paso
            pos[nodo] = (
                min(max(x, margen), max(margen, ancho - margen)),
                min(max(y, margen), max(margen, alto - margen)),
            )
        temperatura *= 0.94

    return pos


def _encajar_en_celda(posiciones, nodos, cx, cy, ancho, alto):
    """Traslada y escala el componente para que quede dentro de su celda."""
    if not nodos:
        return {}
    if len(nodos) == 1:
        return {nodos[0]: (cx + ancho / 2.0, cy + alto / 2.0)}

    xs = [posiciones[n][0] for n in nodos]
    ys = [posiciones[n][1] for n in nodos]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max_x - min_x
    span_y = max_y - min_y
    margen = min(38.0, ancho * 0.12, alto * 0.12)
    util_x = max(1.0, ancho - 2 * margen)
    util_y = max(1.0, alto - 2 * margen)

    escalas = []
    if span_x > 0:
        escalas.append(util_x / span_x)
    if span_y > 0:
        escalas.append(util_y / span_y)
    escala = min(escalas) if escalas else 1.0

    centro_x_local = (min_x + max_x) / 2.0
    centro_y_local = (min_y + max_y) / 2.0
    centro_x = cx + ancho / 2.0
    centro_y = cy + alto / 2.0

    return {
        n: (
            centro_x + (posiciones[n][0] - centro_x_local) * escala,
            centro_y + (posiciones[n][1] - centro_y_local) * escala,
        )
        for n in nodos
    }
