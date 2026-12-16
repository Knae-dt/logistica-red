"""Pruebas de VistaGrafo con QGraphicsView en modo offscreen."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QPointF
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication

from core import cargador
from core.grafo import Grafo
from gui.vista_grafo import VistaGrafo

RAIZ = Path(__file__).resolve().parent.parent
DATASETS = ("base", "aislado", "desconexo", "ciclos")


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _cargar(nombre):
    return cargador.cargar_carpeta(str(RAIZ / "data" / nombre))


def _nueva_vista(qapp, grafo=None, ancho=900, alto=650):
    vista = VistaGrafo()
    vista.resize(ancho, alto)
    vista.show()
    if grafo is not None:
        vista.dibujar(grafo)
    qapp.processEvents()
    return vista


@pytest.mark.parametrize("nombre", DATASETS)
def test_dibujar_datasets_y_llamar_a_todos_los_metodos(qapp, nombre):
    grafo = _cargar(nombre)
    vista = _nueva_vista(qapp, grafo)
    try:
        assert len(vista._nodos_items) == grafo.num_nodos()
        assert len(vista._aristas_items) == grafo.num_aristas()
        nodos = grafo.nodos()
        aristas = grafo.aristas()
        ruta = [aristas[0][0], aristas[0][1]]

        vista.resaltar_ruta(ruta)
        vista.resaltar_aristas([(o, d) for o, d, *_ in aristas[:2]])

        recorrido = {n: (None, i % 4) for i, n in enumerate(nodos)}
        vista.pintar_recorrido_bfs(nodos[0], nodos[-1], recorrido, ruta)

        orden = {n: i + 1 for i, n in enumerate(nodos)}
        arbol = [(o, d) for o, d, *_ in aristas[:2]]
        vista.pintar_recorrido_dfs(nodos[0], orden, arbol)

        mst = [(o, d, c) for o, d, c, *_ in aristas[:2]]
        rechazadas = [(o, d, c) for o, d, c, *_ in aristas[2:]]
        vista.pintar_mst(mst, rechazadas)
        vista.pintar_mst(mst, rechazadas, ocultar_resto=True)
        vista.limpiar_resaltado()
    finally:
        vista.close()


def test_sin_red_y_grafo_vacio_muestran_mensaje_sin_excepciones(qapp, tmp_path):
    vista = _nueva_vista(qapp)
    try:
        assert vista._lbl_vacio.text() == "Sin red cargada"
        assert not vista._lbl_vacio.isHidden()
        vista.resaltar_ruta(["A", "B"])
        vista.resaltar_aristas([("A", "B")])
        vista.pintar_recorrido_bfs("A", "B", {}, [])
        vista.pintar_recorrido_dfs("A", {}, [])
        vista.pintar_mst([])
        vista.limpiar_resaltado()
        vista.reorganizar()
        vista.ajustar_a_ventana()
        assert vista.exportar_png(tmp_path / "vacio.png") is False

        vista.dibujar(Grafo())
        assert vista._lbl_vacio.text() == "Sin red cargada"
        assert not vista._lbl_vacio.isHidden()
    finally:
        vista.close()


def test_grafo_con_una_arista_y_nodos_aislados(qapp):
    g = Grafo()
    g.agregar_nodo("A", "A", "bodega")
    g.agregar_nodo("B", "B", "centro")
    g.agregar_nodo("C", "C", "punto_entrega")
    g.agregar_arista("A", "B", 3.5, 10, True)
    vista = _nueva_vista(qapp, g)
    try:
        assert len(vista._nodos_items) == 3
        assert len(vista._aristas_items) == 1
        vista.resaltar_ruta(["A", "B"])
        vista.pintar_recorrido_bfs("A", "B", {"A": (None, 0), "B": ("A", 1)}, ["A", "B"])
        vista.pintar_recorrido_dfs("A", {"A": 1, "B": 2}, [("A", "B")])
        vista.pintar_mst([("A", "B", 3.5)])
        vista.limpiar_resaltado()
    finally:
        vista.close()


def test_pintar_mst_ambos_sentidos_rechazadas_y_ocultar(qapp):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        resultado_parcial = [("B01", "C01", 12.5)]
        rechazadas = [("B01", "C02", 18.0)]
        vista.pintar_mst(resultado_parcial, rechazadas)
        assert vista._arista_dir[("B01", "C01")]._estilo == "mst"
        assert vista._arista_dir[("C01", "B01")]._estilo == "mst"
        assert vista._arista_dir[("B01", "C02")]._estilo == "rechazada"
        assert "MST: costo total 12.5" in vista._lbl_mst.text()
        assert not vista._lbl_mst.isHidden()

        vista.pintar_mst(resultado_parcial, rechazadas, ocultar_resto=True)
        assert vista._arista_dir[("B01", "C01")].isVisible()
        assert vista._arista_dir[("C01", "B01")].isVisible()
        assert not vista._arista_dir[("B01", "C02")].isVisible()
        vista.limpiar_resaltado()
        assert vista._lbl_mst.isHidden()
    finally:
        vista.close()


def test_pintar_bfs_y_dfs_aplican_marcas_y_estilos(qapp):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        recorrido = {
            "B01": (None, 0),
            "C01": ("B01", 1),
            "P01": ("C01", 2),
        }
        vista.pintar_recorrido_bfs("B01", "P01", recorrido, ["B01", "C01", "P01"])
        assert vista._nodos_items["C01"].insignia == "1"
        assert vista._nodos_items["C01"].color_nivel is not None
        assert vista._nodos_items["B01"].marca_origen
        assert vista._nodos_items["P01"].marca_destino
        assert vista._arista_dir[("B01", "C01")]._estilo == "ruta"
        assert vista._arista_dir[("C01", "P01")]._estilo == "ruta"

        orden = {"B01": 1, "C01": 2, "P01": 3}
        vista.pintar_recorrido_dfs("B01", orden, [("B01", "C01"), ("C01", "P01")])
        assert vista._nodos_items["C01"].insignia == "2"
        assert vista._arista_dir[("B01", "C01")]._estilo == "dfs"
        assert not vista._nodos_items["B02"].insignia
        assert vista._nodos_items["B02"].atenuado
    finally:
        vista.close()


def test_cargar_otra_red_limpia_resaltados_y_redibuja(qapp):
    vista = _nueva_vista(qapp, _cargar("base"))
    try:
        vista.pintar_mst([("B01", "C01", 12.5)])
        assert not vista._lbl_mst.isHidden()
        assert vista._arista_dir[("B01", "C01")]._estilo == "mst"

        grafo_nuevo = _cargar("ciclos")
        vista.dibujar(grafo_nuevo)
        qapp.processEvents()

        assert set(vista._nodos_items) == set(grafo_nuevo.nodos())
        assert all(a._estilo == "base" for a in vista._aristas_items)
        assert all(n.color_nivel is None and not n.resaltado for n in vista._nodos_items.values())
        assert all(not n.marca_origen and not n.marca_destino for n in vista._nodos_items.values())
        assert vista._lbl_mst.isHidden()

        vista.pintar_recorrido_dfs("B01", {"B01": 1}, [])
        assert vista._nodos_items["B01"].insignia == "1"
        vista.dibujar(_cargar("aislado"))
        qapp.processEvents()
        assert vista._nodos_items["B01"].insignia is None
    finally:
        vista.close()


def test_red_queda_ajustada_al_cargar_sin_pulsar_boton(qapp):
    vista = _nueva_vista(qapp)
    try:
        vista.scale(2.5, 2.5)
        vista.dibujar(_cargar("base"))
        qapp.processEvents()
        qapp.processEvents()

        vp = vista.viewport().rect()
        mapeado = vista.mapFromScene(vista.sceneRect()).boundingRect()
        assert mapeado.left() >= vp.left() - 2
        assert mapeado.top() >= vp.top() - 2
        assert mapeado.right() <= vp.right() + 2
        assert mapeado.bottom() <= vp.bottom() + 2
        proporcion = max(mapeado.width() / max(1, vp.width()), mapeado.height() / max(1, vp.height()))
        assert proporcion > 0.85

        vista.dibujar(_cargar("desconexo"))
        qapp.processEvents()
        mapeado = vista.mapFromScene(vista.sceneRect()).boundingRect()
        assert mapeado.right() <= vp.right() + 2
        assert mapeado.bottom() <= vp.bottom() + 2
    finally:
        vista.close()


def test_arrastrar_nodo_actualiza_aristas_y_reorganizar(qapp):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        nodo = vista._nodos_items["B01"]
        arista = vista._arista_dir[("B01", "C01")]
        inicio = QPointF(arista._path.pointAtPercent(0.0))
        nodo.setPos(nodo.pos() + QPointF(35, 20))
        qapp.processEvents()
        fin = arista._path.pointAtPercent(0.0)
        assert (fin - inicio).manhattanLength() > 1

        vista.reorganizar()
        qapp.processEvents()
        assert abs(nodo.pos().x()) <= 1045
        assert abs(nodo.pos().y()) <= 745
    finally:
        vista.close()


def test_mas_de_300_nodos_desactiva_pesos_y_flechas(qapp):
    g = Grafo()
    for i in range(305):
        tipo = ("bodega", "centro", "punto_entrega")[i % 3]
        g.agregar_nodo(f"N{i}", f"Nodo {i}", tipo)
    for i in range(304):
        g.agregar_arista(f"N{i}", f"N{i + 1}", 1.0, 10, True)
    vista = _nueva_vista(qapp, g)
    try:
        assert all(not a._mostrar_costos for a in vista._aristas_items)
        assert all(not a._mostrar_capacidades for a in vista._aristas_items)
        assert all(not a._mostrar_flechas for a in vista._aristas_items)
        assert not vista.chk_costos.isEnabled()
        assert not vista.chk_capacidades.isEnabled()
    finally:
        vista.close()


def test_exportar_png_con_mst(qapp, tmp_path):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        vista.pintar_mst(
            [("B01", "C01", 12.5), ("B02", "C02", 14.0), ("B01", "C02", 18.0)],
            [("C01", "C02", 10.0)],
        )
        ruta = tmp_path / "grafo.png"
        assert vista.exportar_png(ruta) is True
        assert ruta.exists() and ruta.stat().st_size > 0
        imagen = QImage(str(ruta))
        assert not imagen.isNull()
        assert imagen.width() > 0 and imagen.height() > 0
    finally:
        vista.close()
