"""Lectura y validación de la red desde CSV o JSON."""

import csv
import json
import math
import os

from core.errores import ErrorCarga, ErrorGrafo
from core.grafo import Grafo

CAMPOS_NODOS = ("id_nodo", "nombre", "tipo")
CAMPOS_ARISTAS = ("origen", "destino", "costo_distancia", "capacidad_max")

_VERDADERO = {"true", "1", "si", "sí", "s", "yes", "verdadero"}
_FALSO = {"false", "0", "no", "n", "falso"}


# ---------- Funciones públicas ----------
def cargar_csv(ruta_nodos, ruta_aristas):
    """Lee nodos.csv y aristas.csv y devuelve un Grafo."""
    nodos = _leer_csv(ruta_nodos, CAMPOS_NODOS)
    aristas = _leer_csv(ruta_aristas, CAMPOS_ARISTAS)
    return _construir(nodos, aristas, ruta_nodos, ruta_aristas)


def cargar_json(ruta):
    """Lee un JSON con las listas 'nodos' y 'aristas' y devuelve un Grafo."""
    if not os.path.isfile(ruta):
        raise ErrorCarga(f"No se encontró el archivo: {ruta}")
    try:
        with open(ruta, encoding="utf-8-sig") as f:
            datos = json.load(f)
    except json.JSONDecodeError as e:
        raise ErrorCarga(f"JSON mal formado en {ruta}: {e}") from e
    except (OSError, UnicodeDecodeError) as e:
        raise ErrorCarga(f"No se pudo leer {ruta}: {e}") from e

    if not isinstance(datos, dict) or not isinstance(datos.get("nodos"), list):
        raise ErrorCarga(f"{ruta}: el JSON debe ser un objeto con la lista 'nodos' "
                         f"(y opcionalmente 'aristas')")
    aristas = datos.get("aristas", [])
    if not isinstance(aristas, list):
        raise ErrorCarga(f"{ruta}: 'aristas' debe ser una lista")

    return _construir(_filas_json(datos["nodos"], "nodos", ruta),
                      _filas_json(aristas, "aristas", ruta), ruta, ruta)


def cargar_carpeta(carpeta):
    """Carga nodos.csv + aristas.csv de una carpeta, o red.json si no están."""
    nodos = os.path.join(carpeta, "nodos.csv")
    aristas = os.path.join(carpeta, "aristas.csv")
    if os.path.isfile(nodos) and os.path.isfile(aristas):
        return cargar_csv(nodos, aristas)
    ruta_json = os.path.join(carpeta, "red.json")
    if os.path.isfile(ruta_json):
        return cargar_json(ruta_json)
    raise ErrorCarga(f"En '{carpeta}' no hay nodos.csv y aristas.csv ni red.json")


# ---------- Lectura ----------
def _leer_csv(ruta, requeridas):
    """Devuelve una lista de (referencia, fila) con claves en minúscula."""
    if not os.path.isfile(ruta):
        raise ErrorCarga(f"No se encontró el archivo: {ruta}")
    try:
        with open(ruta, newline="", encoding="utf-8-sig") as f:
            lector = csv.DictReader(f, skipinitialspace=True)
            if lector.fieldnames is None:
                raise ErrorCarga(f"El archivo está vacío: {ruta}")
            campos = [c.strip().lower() for c in lector.fieldnames]
            faltan = [c for c in requeridas if c not in campos]
            if faltan:
                raise ErrorCarga(f"{os.path.basename(ruta)}: faltan las columnas "
                                 f"{', '.join(faltan)}")
            filas = []
            for n, fila in enumerate(lector, start=2):
                limpia = {k.strip().lower(): (v or "").strip()
                          for k, v in fila.items() if k is not None}
                if any(limpia.values()):          # ignora líneas en blanco
                    filas.append((f"línea {n}", limpia))
            return filas
    except (OSError, UnicodeDecodeError, csv.Error) as e:
        raise ErrorCarga(f"No se pudo leer {ruta}: {e}") from e


def _filas_json(items, nombre, ruta):
    filas = []
    for i, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ErrorCarga(f"{os.path.basename(ruta)}, {nombre}[{i}]: debe ser un objeto")
        filas.append((f"{nombre}[{i}]", {str(k).strip().lower(): v for k, v in item.items()}))
    return filas


# ---------- Construcción y validación ----------
def _construir(filas_nodos, filas_aristas, archivo_nodos, archivo_aristas):
    if not filas_nodos:
        raise ErrorCarga(f"{os.path.basename(str(archivo_nodos))}: no contiene nodos")

    g = Grafo()
    for ref, fila in filas_nodos:
        id_nodo = _texto(fila.get("id_nodo", fila.get("id")))
        if not id_nodo:
            raise ErrorCarga(_msg(archivo_nodos, ref, "falta el id del nodo"))
        tipo = _texto(fila.get("tipo"))
        if not tipo:
            raise ErrorCarga(_msg(archivo_nodos, ref, f"el nodo '{id_nodo}' no tiene tipo"))
        nombre = _texto(fila.get("nombre")) or id_nodo
        x = _coordenada(fila.get("x"), "x", ref, archivo_nodos)
        y = _coordenada(fila.get("y"), "y", ref, archivo_nodos)
        try:
            g.agregar_nodo(id_nodo, nombre, tipo, x, y)
        except ErrorGrafo as e:
            raise ErrorCarga(_msg(archivo_nodos, ref, str(e))) from e

    for ref, fila in filas_aristas:
        origen = _texto(fila.get("origen"))
        destino = _texto(fila.get("destino"))
        if not origen or not destino:
            raise ErrorCarga(_msg(archivo_aristas, ref, "falta el origen o el destino"))
        for extremo in (origen, destino):
            if not g.existe_nodo(extremo):
                raise ErrorCarga(_msg(archivo_aristas, ref,
                                      f"el nodo '{extremo}' no está definido en los nodos"))
        costo = _numero(fila.get("costo_distancia"), "costo_distancia", ref, archivo_aristas)
        capacidad = _numero(fila.get("capacidad_max"), "capacidad_max", ref, archivo_aristas)
        activa = _booleano(fila.get("activa"), ref, archivo_aristas)
        try:
            g.agregar_arista(origen, destino, costo, capacidad, activa)
        except ErrorGrafo as e:
            raise ErrorCarga(_msg(archivo_aristas, ref, str(e))) from e
    return g


# ---------- Utilidades ----------
def _msg(archivo, ref, detalle):
    return f"{os.path.basename(str(archivo))}, {ref}: {detalle}"


def _texto(valor):
    return "" if valor is None else str(valor).strip()


def _numero(valor, campo, ref, archivo):
    texto = _texto(valor)
    try:
        if isinstance(valor, bool):
            raise ValueError
        numero = float(texto)
    except ValueError:
        raise ErrorCarga(_msg(archivo, ref, f"'{campo}' debe ser un número (se leyó '{texto}')"))
    if not math.isfinite(numero) or numero < 0:
        raise ErrorCarga(_msg(archivo, ref, f"'{campo}' debe ser un número no negativo"))
    return numero


def _coordenada(valor, campo, ref, archivo):
    texto = _texto(valor)
    if texto == "":
        return None
    try:
        numero = float(texto)
    except ValueError:
        raise ErrorCarga(_msg(archivo, ref, f"'{campo}' debe ser un número (se leyó '{texto}')"))
    if not math.isfinite(numero):
        raise ErrorCarga(_msg(archivo, ref, f"'{campo}' no es un número válido"))
    return numero


def _booleano(valor, ref, archivo):
    if isinstance(valor, bool):
        return valor
    texto = _texto(valor).lower()
    if texto == "":
        return True                      # si no viene la columna, la arista está activa
    if texto in _VERDADERO:
        return True
    if texto in _FALSO:
        return False
    raise ErrorCarga(_msg(archivo, ref, f"'activa' debe ser true/false (se leyó '{texto}')"))