"""Pruebas de la fila/columna Σ en las matrices BFS, DFS y MST."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

from gui.paneles.panel_bfs import PanelBfs
from gui.paneles.panel_dfs import PanelDfs
from gui.paneles.panel_mst import PanelMst
from services.red_service import RedService

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def _servicio(nombre):
    servicio = RedService()
    servicio.cargar_carpeta(str(RAIZ / "data" / nombre))
    return servicio


def _assert_estilo_totales(tabla, n):
    celdas_totales = (
        [(i, n) for i in range(n)]
        + [(n, j) for j in range(n)]
    )
    for i, j in celdas_totales:
        celda = tabla.item(i, j)
        assert celda is not None
        assert celda.font().bold()
        assert int(celda.textAlignment()) == int(Qt.AlignmentFlag.AlignCenter)
        assert celda.background().color().name() == "#e3edf7"
        assert not (celda.flags() & Qt.ItemFlag.ItemIsEditable)
        assert not (celda.flags() & Qt.ItemFlag.ItemIsSelectable)
        assert celda.toolTip() == ""

    esquina = tabla.item(n, n)
    assert esquina is not None
    assert esquina.font().bold()
    assert int(esquina.textAlignment()) == int(Qt.AlignmentFlag.AlignCenter)
    assert esquina.background().color().name() == "#c9ddf0"
    assert not (esquina.flags() & Qt.ItemFlag.ItemIsEditable)
    assert not (esquina.flags() & Qt.ItemFlag.ItemIsSelectable)
    assert esquina.toolTip() == ""
    assert tabla.horizontalHeaderItem(n).toolTip() == ""
    assert tabla.verticalHeaderItem(n).toolTip() == ""


def _assert_totales_base(tabla):
    n = 7
    assert tabla.rowCount() == n + 1
    assert tabla.columnCount() == n + 1
    assert tabla.horizontalHeaderItem(n).text() == "Σ"
    assert tabla.verticalHeaderItem(n).text() == "Σ"
    assert [tabla.item(i, n).text() for i in range(n)] == [
        "2", "1", "3", "3", "0", "0", "0"
    ]
    assert [tabla.item(n, j).text() for j in range(n)] == [
        "1", "1", "1", "2", "1", "2", "1"
    ]
    assert tabla.item(n, n).text() == "9"
    _assert_estilo_totales(tabla, n)


def test_panel_bfs_matriz_totales_base(qapp):
    servicio = _servicio("base")
    panel = PanelBfs(servicio, None)
    panel.actualizar()
    qapp.processEvents()
    try:
        tabla = panel.tabla_matriz
        _assert_totales_base(tabla)
        assert tabla.item(0, 2).text() == "1"  # B01 -> C01 activa
        assert tabla.item(0, 0).text() == "0"
    finally:
        panel.close()


def test_panel_dfs_matriz_totales_base_y_resumen_intacta(qapp):
    servicio = _servicio("base")
    panel = PanelDfs(servicio, None)
    panel.actualizar()
    qapp.processEvents()
    try:
        tabla = panel.tabla_matriz
        _assert_totales_base(tabla)
        assert tabla.item(0, 2).text() == "1"  # B01 -> C01 activa
        assert tabla.item(0, 0).text() == "0"

        # La Matriz Resumen DFS no es una matriz de adyacencia: no se toca.
        resumen = panel.tabla_resumen
        assert resumen.columnCount() == 5
        assert [
            resumen.horizontalHeaderItem(j).text() for j in range(5)
        ] == ["Vértice", "Padre", "desc.", "Final", "d/f"]
        assert resumen.rowCount() == 0
    finally:
        panel.close()


@pytest.mark.parametrize("nombre", ["aislado", "desconexo"])
def test_totales_aislado_y_desconexo_sin_excepciones(qapp, nombre):
    servicio = _servicio(nombre)
    n = len(servicio.grafo.nodos())
    panel_bfs = PanelBfs(servicio, None)
    panel_dfs = PanelDfs(servicio, None)
    panel_mst = PanelMst(servicio, None)
    try:
        panel_bfs.actualizar()
        panel_dfs.actualizar()
        panel_mst.actualizar()
        qapp.processEvents()
        for tabla in (
            panel_bfs.tabla_matriz,
            panel_dfs.tabla_matriz,
            panel_mst.tabla_matriz_pesos,
        ):
            assert tabla.rowCount() == n + 1
            assert tabla.columnCount() == n + 1
            assert tabla.horizontalHeaderItem(n).text() == "Σ"
            assert tabla.verticalHeaderItem(n).text() == "Σ"
            assert tabla.item(n, n) is not None
            _assert_estilo_totales(tabla, n)
    finally:
        panel_bfs.close()
        panel_dfs.close()
        panel_mst.close()


def test_matrices_sin_red_quedan_vacias(qapp, monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    casos = (
        (PanelBfs, "tabla_matriz"),
        (PanelDfs, "tabla_matriz"),
        (PanelMst, "tabla_matriz_pesos"),
    )
    for clase, atributo in casos:
        panel = clase(RedService(), None)
        try:
            panel.actualizar()
            qapp.processEvents()
            tabla = getattr(panel, atributo)
            assert tabla.rowCount() == 0
            assert tabla.columnCount() == 0
        finally:
            panel.close()
