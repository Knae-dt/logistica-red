"""Estadísticas descriptivas de la red: grados, densidad, costos y capacidades."""


def calcular(grafo, solo_activas=True):
    """Devuelve un diccionario con las estadísticas de la red.

    Por defecto solo cuenta las aristas activas, igual que los algoritmos.
    """
    nodos = grafo.nodos()
    n = len(nodos)
    aristas = grafo.aristas(solo_activas=solo_activas)
    m = len(aristas)

    g_sal = {u: 0 for u in nodos}
    g_ent = {u: 0 for u in nodos}
    costos = []
    capacidades = []
    for origen, destino, costo, capacidad, _ in aristas:
        g_sal[origen] += 1
        g_ent[destino] += 1
        costos.append(costo)
        capacidades.append(capacidad)
    g_tot = {u: g_sal[u] + g_ent[u] for u in nodos}

    promedio_dirigido = m / n if n else 0.0
    return {
        "nodos": n,
        "aristas": m,
        "densidad": m / (n * (n - 1)) if n > 1 else 0.0,
        "grados": {"entrada": g_ent, "salida": g_sal, "total": g_tot},
        "grado_promedio": {
            "entrada": promedio_dirigido,
            "salida": promedio_dirigido,
            "total": 2 * m / n if n else 0.0,
        },
        "nodo_mayor_grado": _maximo(g_tot),
        "aislados": [u for u in nodos if g_tot[u] == 0],
        "grado_promedio_por_tipo": _promedio_por_tipo(grafo, g_tot),
        "costo": _resumen(costos),
        "capacidad": _resumen(capacidades),
    }


def distribucion(grados):
    """Convierte {nodo: grado} en una lista ordenada de (grado, cantidad de nodos)."""
    conteo = {}
    for g in grados.values():
        conteo[g] = conteo.get(g, 0) + 1
    return sorted(conteo.items())


# ---------- Internos ----------
def _maximo(grados):
    mejor = None
    for nodo, g in grados.items():
        if mejor is None or g > mejor[1]:
            mejor = (nodo, g)
    return mejor


def _promedio_por_tipo(grafo, grados):
    sumas, cuentas = {}, {}
    for nodo, g in grados.items():
        tipo = grafo.info_nodo(nodo)["tipo"]
        sumas[tipo] = sumas.get(tipo, 0) + g
        cuentas[tipo] = cuentas.get(tipo, 0) + 1
    return {t: sumas[t] / cuentas[t] for t in sumas}


def _resumen(valores):
    if not valores:
        return {"min": None, "max": None, "promedio": None, "total": None}
    total = sum(valores)
    return {
        "min": min(valores),
        "max": max(valores),
        "promedio": total / len(valores),
        "total": total,
    }