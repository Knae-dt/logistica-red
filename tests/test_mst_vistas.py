"""Pruebas de la matriz/lista del MST (dirigidas) y del panel MST en offscreen."""

import inspect
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox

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


def _servicio_csv_no_dirigido():
    servicio = RedService()
    servicio.cargar_csv(
        str(RAIZ / "data" / "base" / "nodos.csv"),
        str(RAIZ / "data" / "base" / "aristas_no_dirigida.csv"),
    )
    return servicio


def _indice(nodos, nodo):
    return nodos.index(nodo)


def _assert_diagonal_cero(filas):
    total = len(filas)
    assert all(len(fila) == total for fila in filas)
    for i in range(total):
        assert filas[i][i] == "0"


# ---------- Matriz de adyacencia con pesos (dirigida) ----------
def test_matriz_pesos_base_dirigida():
    servicio = _servicio("base")
    nodos, filas = servicio.matriz_pesos_vista()
    assert nodos == ["B01", "B02", "C01", "C02", "P01", "P02", "P03"]
    _assert_diagonal_cero(filas)
    assert filas == [
        ["0", "0", "12.5", "18", "0", "0", "0"],
        ["0", "0", "0", "14", "0", "0", "0"],
        ["12.5", "0", "0", "0", "6.2", "9.8", "0"],
        ["0", "14", "0", "0", "0", "7.5", "11.3"],
        ["0", "0", "0", "0", "0", "0", "0"],
        ["0", "0", "0", "0", "0", "0", "0"],
        ["0", "0", "0", "0", "0", "0", "0"],
    ]
    # Dirigida: B01->C02 existe (18) pero C02->B01 no (0).
    assert filas[_indice(nodos, "B01")][_indice(nodos, "C02")] == "18"
    assert filas[_indice(nodos, "C02")][_indice(nodos, "B01")] == "0"
    # La arista P01-P02 está inactiva.
    assert filas[_indice(nodos, "P01")][_indice(nodos, "P02")] == "0"
    assert filas[_indice(nodos, "P02")][_indice(nodos, "P01")] == "0"
    assert all("∞" not in fila for fila in filas)


@pytest.mark.parametrize("origen_datos", ["base", "no_dirigida"])
def test_matriz_pesos_mismos_ceros_que_matriz_adyacencia(origen_datos):
    servicio = (
        _servicio("base")
        if origen_datos == "base"
        else _servicio_csv_no_dirigido()
    )
    nodos, filas = servicio.matriz_pesos_vista()
    nodos_ady, filas_ady = servicio.matriz_adyacencia_vista()
    assert nodos == nodos_ady
    for i, fila in enumerate(filas):
        for j, valor in enumerate(fila):
            assert (valor == "0") == (filas_ady[i][j] == "0")
            if valor != "0":
                assert filas_ady[i][j] == "1"


def test_matriz_pesos_sin_parametros():
    parametros = list(
        inspect.signature(RedService.matriz_pesos_vista).parameters
    )
    assert parametros == ["self"]
    servicio = _servicio("base")
    nodos, _filas = servicio.matriz_pesos_vista()
    assert len(nodos) == 7


def test_totales_matriz_adyacencia_base():
    servicio = _servicio("base")
    filas, columnas, total = servicio.totales_matriz_adyacencia()
    assert filas == [2, 1, 3, 3, 0, 0, 0]
    assert columnas == [1, 1, 1, 2, 1, 2, 1]
    assert total == 9


def test_totales_matriz_adyacencia_no_dirigida():
    servicio = _servicio_csv_no_dirigido()
    filas, columnas, total = servicio.totales_matriz_adyacencia()
    assert filas == [2, 1, 3, 4, 1, 2, 1]
    assert columnas == [2, 1, 3, 4, 1, 2, 1]
    assert total == 14
    for fila, columna in zip(filas, columnas):
        assert fila == columna


def test_totales_matriz_pesos_base():
    servicio = _servicio("base")
    filas, columnas, total = servicio.totales_matriz_pesos()
    assert filas == ["30.5", "14", "28.5", "32.8", "0", "0", "0"]
    assert columnas == [
        "12.5", "14", "12.5", "32", "6.2", "17.3", "11.3"
    ]
    assert total == "105.8"


def test_totales_matriz_pesos_no_dirigida():
    servicio = _servicio_csv_no_dirigido()
    filas, columnas, total = servicio.totales_matriz_pesos()
    assert filas == [
        "30.5", "14", "28.5", "50.8", "6.2", "17.3", "11.3"
    ]
    assert columnas == filas
    assert total == "158.6"
    for fila, columna in zip(filas, columnas):
        assert fila == columna


def test_lista_pesos_vista_eliminada():
    servicio = _servicio("base")
    assert not hasattr(servicio, "lista_pesos_vista")


# ---------- Lista de adyacencia (la misma de BFS/DFS) ----------
def test_lista_adyacencia_base_y_orden_con_inicio():
    servicio = _servicio("base")
    texto = servicio.lista_adyacencia_vista()
    lineas = texto.splitlines()
    assert lineas[0] == "B01 -> C01 -> C02 -> null"
    assert lineas == servicio.lista_adyacencia_vista(inicio=None).splitlines()

    texto_inicio = servicio.lista_adyacencia_vista(inicio="C02")
    lineas_inicio = texto_inicio.splitlines()
    assert lineas_inicio[0] == "C02 -> P02 -> B02 -> P03 -> null"
    assert lineas_inicio[1:] == [linea for linea in lineas if not linea.startswith("C02 -> ")]


# ---------- Panel MST ----------
def _panel(servicio):
    panel = PanelMst(servicio, None)
    panel.actualizar()
    return panel


def _contar_celdas_resaltadas(tabla):
    total = 0
    for i in range(tabla.rowCount() - 1):
        for j in range(tabla.columnCount() - 1):
            celda = tabla.item(i, j)
            if celda is None:
                continue
            if (
                celda.font().bold()
                and celda.background().style() != Qt.BrushStyle.NoBrush
            ):
                total += 1
    return total


def test_panel_mst_pestanas_tooltips_y_carga_inicial(qapp):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        assert panel.pestanas.count() == 3
        titulos = [
            panel.pestanas.tabText(i) for i in range(panel.pestanas.count())
        ]
        assert titulos == [
            "Paso a paso",
            "Matriz de adyacencia (pesos)",
            "Lista de adyacencia",
        ]
        for i in range(3):
            assert panel.pestanas.tabToolTip(i) == ""
        for boton in (
            panel.btn_reiniciar,
            panel.btn_anterior,
            panel.btn_siguiente,
            panel.btn_reproducir,
            panel.btn_ver_completo,
        ):
            assert boton.toolTip()
        tabla = panel.tabla_matriz_pesos
        assert tabla.rowCount() == 8
        assert tabla.columnCount() == 8
        assert tabla.horizontalHeaderItem(0).text() == "B01"
        assert tabla.verticalHeaderItem(0).text() == "B01"
        assert tabla.item(0, 2).text() == "12.5"
        assert tabla.item(2, 0).text() == "12.5"
        assert tabla.item(0, 3).text() == "18"
        assert tabla.item(3, 0).text() == "0"
        assert tabla.item(0, 0).text() == "0"
        assert tabla.showGrid()
        assert panel.texto_lista_pesos.isReadOnly()
        assert (
            panel.texto_lista_pesos.toPlainText()
            == servicio.lista_adyacencia_vista(inicio="B01")
        )

        # La casilla troncal no vuelve a llenar la matriz.
        panel.chk_troncal.setChecked(False)
        qapp.processEvents()
        assert panel.tabla_matriz_pesos.rowCount() == 8
        assert panel.tabla_matriz_pesos.columnCount() == 8
        panel.chk_troncal.setChecked(True)
        qapp.processEvents()
        assert panel.tabla_matriz_pesos.rowCount() == 8

        # La lista se refresca al cambiar el origen.
        panel.combo_origen.setCurrentText("C02")
        qapp.processEvents()
        assert (
            panel.texto_lista_pesos.toPlainText()
            == servicio.lista_adyacencia_vista(inicio="C02")
        )
        assert panel.texto_lista_pesos.toPlainText().splitlines()[0].startswith(
            "C02 -> "
        )
    finally:
        panel.close()


def test_panel_mst_resalta_arbol_completo_y_troncal(qapp, monkeypatch):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)

        panel.chk_troncal.setChecked(False)
        qapp.processEvents()
        panel.btn_calcular.click()
        qapp.processEvents()
        assert panel._resultado is not None
        panel.btn_ver_completo.click()
        qapp.processEvents()
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 8
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 8
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 61.3"
        )
        # Solo se resaltan celdas con valor distinto de "0".
        resaltadas = [
            (i, j)
            for i in range(panel.tabla_matriz_pesos.rowCount() - 1)
            for j in range(panel.tabla_matriz_pesos.columnCount() - 1)
            if panel.tabla_matriz_pesos.item(i, j).font().bold()
        ]
        assert all(
            panel.tabla_matriz_pesos.item(i, j).text() != "0"
            for i, j in resaltadas
        )

        panel.chk_troncal.setChecked(True)
        qapp.processEvents()
        assert panel.tabla_matriz_pesos.rowCount() == 8
        panel.btn_calcular.click()
        qapp.processEvents()
        assert panel.tabla_matriz_pesos.rowCount() == 8
        panel.btn_ver_completo.click()
        qapp.processEvents()
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 5
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 5
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 44.5"
        )
    finally:
        panel.close()


def test_panel_mst_clic_fila_sigue_estado_sin_recalcular(qapp, monkeypatch):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        panel.chk_troncal.setChecked(False)
        qapp.processEvents()
        panel.btn_calcular.click()
        qapp.processEvents()
        panel.btn_ver_completo.click()
        qapp.processEvents()
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 8

        def _no_recalcular(*_args, **_kwargs):
            raise AssertionError("No se debe recalcular el MST")

        monkeypatch.setattr(servicio, "mst", _no_recalcular)
        monkeypatch.setattr(servicio, "traza_mst", _no_recalcular)
        panel.tabla_kruskal.cellClicked.emit(0, 0)
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 1 de 6"
        # Primera arista de Kruskal: C01-P01 = 6.2 (solo existe C01->P01).
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 1
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 1
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 6.2"
        )
    finally:
        panel.close()


@pytest.mark.parametrize("nombre", ["aislado", "desconexo"])
def test_panel_mst_datasets_aislado_y_desconexo_sin_excepciones(
    qapp, nombre, monkeypatch
):
    servicio = _servicio(nombre)
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        total_nodos = len(servicio.grafo.nodos())
        for troncal in (True, False):
            panel.chk_troncal.setChecked(troncal)
            qapp.processEvents()
            for algoritmo in (0, 1):
                panel.combo_algoritmo.setCurrentIndex(algoritmo)
                if panel.combo_origen.count():
                    panel.combo_origen.setCurrentIndex(0)
                qapp.processEvents()
                panel.btn_calcular.click()
                qapp.processEvents()
                assert panel.tabla_matriz_pesos.rowCount() == total_nodos + 1
                assert panel.tabla_matriz_pesos.columnCount() == total_nodos + 1
                texto_sin_marcas = panel.texto_lista_pesos.toPlainText().replace(
                    " ✓", ""
                )
                assert texto_sin_marcas == servicio.lista_adyacencia_vista(
                    inicio=panel.combo_origen.currentText() or None
                )
    finally:
        panel.close()


def test_panel_mst_sin_red_pestanas_vacias(qapp, monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: None)
    panel = PanelMst(RedService(), None)
    try:
        assert panel.tabla_matriz_pesos.rowCount() == 0
        assert panel.tabla_matriz_pesos.columnCount() == 0
        assert panel.texto_lista_pesos.toPlainText() == ""
        assert panel.lbl_paso.text() == "Paso 0 de 0"
        assert not panel.btn_reiniciar.isEnabled()
        assert not panel.btn_anterior.isEnabled()
        assert not panel.btn_siguiente.isEnabled()
        assert not panel.btn_reproducir.isEnabled()
        assert not panel.btn_ver_completo.isEnabled()
        panel.btn_siguiente.click()
        panel.btn_ver_completo.click()
        panel.btn_reproducir.click()
        qapp.processEvents()
        panel.actualizar()
        qapp.processEvents()
        assert panel.tabla_matriz_pesos.rowCount() == 0
        assert panel.tabla_matriz_pesos.columnCount() == 0
        assert panel.texto_lista_pesos.toPlainText() == ""
        assert panel.lbl_mst_matriz.text() == ""
        assert panel.lbl_paso.text() == "Paso 0 de 0"
        assert not panel.btn_siguiente.isEnabled()
    finally:
        panel.close()


def test_panel_mst_kruskal_pasos_base_completa(qapp, monkeypatch):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        panel.chk_troncal.setChecked(False)
        qapp.processEvents()
        panel.btn_calcular.click()
        qapp.processEvents()

        assert panel.lbl_paso.text() == "Paso 0 de 6"
        assert panel.lbl_descripcion.text() == (
            "Pulsa Siguiente o Reproducir para construir el MST"
        )
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 0
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 0
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 0"
        )
        assert panel.tabla_kruskal.selectedItems() == []
        assert not panel.btn_anterior.isEnabled()
        assert panel.btn_siguiente.isEnabled()
        assert panel.btn_reiniciar.isEnabled()
        assert panel.btn_reproducir.isEnabled()
        assert panel.btn_ver_completo.isEnabled()
        assert panel._ultimas_rechazadas_vista == []

        panel.btn_siguiente.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 1 de 6"
        assert panel.lbl_descripcion.text() == (
            "Paso 1: se agrega la arista C01-P01 (6.2) porque no forma ciclo"
        )
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 1
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 6.2"
        )
        assert panel.btn_anterior.isEnabled()
        assert panel.tabla_kruskal.currentRow() == 0
        assert panel._ultimas_rechazadas_vista == []

        for _ in range(5):
            panel.btn_siguiente.click()
            qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 6 de 6"
        assert panel.lbl_descripcion.text() == (
            "Paso 6: se agrega la arista B02-C02 (14) porque no forma ciclo"
        )
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 8
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 8
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 61.3"
        )
        assert panel.tabla_kruskal.currentRow() == 5
        assert not panel.btn_siguiente.isEnabled()
        assert panel._ultimas_rechazadas_vista == panel._resultado["rechazadas"]

        panel.btn_anterior.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 5 de 6"
        assert panel.btn_siguiente.isEnabled()
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) < 8
        assert panel._ultimas_rechazadas_vista == []

        panel.btn_reiniciar.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 0 de 6"
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 0
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 0
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 0"
        )
        assert panel.tabla_kruskal.selectedItems() == []

        panel.btn_ver_completo.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 6 de 6"
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 8
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 8
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 61.3"
        )
    finally:
        panel.close()


def test_panel_mst_kruskal_pasos_red_troncal(qapp, monkeypatch):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        assert panel.chk_troncal.isChecked()
        panel.btn_calcular.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 0 de 3"
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 0

        panel.btn_ver_completo.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 3 de 3"
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 44.5"
        )
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 5
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 5
    finally:
        panel.close()


def test_panel_mst_prim_pasos_base(qapp, monkeypatch):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        panel.chk_troncal.setChecked(False)
        panel.combo_algoritmo.setCurrentIndex(1)
        panel.combo_origen.setCurrentText("B01")
        qapp.processEvents()
        panel.btn_calcular.click()
        qapp.processEvents()

        assert panel.lbl_paso.text() == "Paso 0 de 6"
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 0
        assert panel.tabla_prim.rowCount() == 7

        panel.btn_siguiente.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 1 de 6"
        assert panel.lbl_descripcion.text() == (
            "Paso 1: entra el vértice B01 y se elige la arista B01-C01 (12.5)"
        )
        assert panel.tabla_prim.currentRow() == 0

        for _ in range(5):
            panel.btn_siguiente.click()
            qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 6 de 6"
        assert panel.lbl_descripcion.text().endswith(" · árbol completo")
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 8
        assert panel.texto_lista_pesos.toPlainText().count(" ✓") == 8
        assert panel.lbl_mst_matriz.text() == (
            "Aristas del MST resaltadas · Σ = 61.3"
        )
        assert panel.tabla_prim.currentRow() == 5
        assert not panel.btn_siguiente.isEnabled()
    finally:
        panel.close()


def test_panel_mst_reproduccion_con_temporizador(qapp, monkeypatch):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        panel.chk_troncal.setChecked(False)
        qapp.processEvents()
        panel.btn_calcular.click()
        qapp.processEvents()

        panel.btn_reproducir.click()
        qapp.processEvents()
        assert panel._temporizador.isActive()
        assert panel.btn_reproducir.text() == "Pausar"
        assert panel.lbl_paso.text() == "Paso 0 de 6"

        for _ in range(3):
            panel._temporizador.timeout.emit()
            qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 3 de 6"

        for _ in range(3):
            panel._temporizador.timeout.emit()
            qapp.processEvents()
        assert panel._indice_paso == 6
        assert panel.lbl_paso.text() == "Paso 6 de 6"
        assert not panel._temporizador.isActive()
        assert panel.btn_reproducir.text() == "Reproducir"

        panel.btn_reproducir.click()
        qapp.processEvents()
        assert panel._temporizador.isActive()
        assert panel.lbl_paso.text() == "Paso 0 de 6"
        panel.btn_reproducir.click()
        qapp.processEvents()
        assert not panel._temporizador.isActive()
        assert panel.btn_reproducir.text() == "Reproducir"
    finally:
        panel.close()


def test_panel_mst_cambiar_algoritmo_reinicia_paso(qapp, monkeypatch):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        panel.chk_troncal.setChecked(False)
        qapp.processEvents()
        panel.btn_calcular.click()
        qapp.processEvents()
        panel.btn_ver_completo.click()
        qapp.processEvents()
        assert panel.lbl_paso.text() == "Paso 6 de 6"

        panel.btn_reproducir.click()
        qapp.processEvents()
        assert panel._temporizador.isActive()
        panel.combo_algoritmo.setCurrentIndex(1)
        qapp.processEvents()
        assert not panel._temporizador.isActive()
        assert panel._indice_paso == 0
        assert panel.lbl_paso.text() == "Paso 0 de 0"
        assert _contar_celdas_resaltadas(panel.tabla_matriz_pesos) == 0
        assert not panel.btn_siguiente.isEnabled()
        assert not panel.btn_reproducir.isEnabled()
    finally:
        panel.close()


@pytest.mark.parametrize("nombre", ["aislado", "desconexo"])
def test_panel_mst_pasos_redes_aislado_y_desconexo_sin_excepciones(
    qapp, nombre, monkeypatch
):
    servicio = _servicio(nombre)
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        for troncal in (True, False):
            panel.chk_troncal.setChecked(troncal)
            qapp.processEvents()
            for algoritmo in (0, 1):
                panel.combo_algoritmo.setCurrentIndex(algoritmo)
                if panel.combo_origen.count():
                    panel.combo_origen.setCurrentIndex(0)
                qapp.processEvents()
                panel.btn_calcular.click()
                qapp.processEvents()
                panel.btn_ver_completo.click()
                qapp.processEvents()
                panel.btn_anterior.click()
                panel.btn_reiniciar.click()
                panel.btn_reproducir.click()
                panel._temporizador.timeout.emit()
                panel._temporizador.timeout.emit()
                if panel._temporizador.isActive():
                    panel.btn_reproducir.click()
                qapp.processEvents()
                assert panel._indice_paso >= 0
                assert not panel._temporizador.isActive()
    finally:
        panel.close()


def test_panel_mst_matriz_pesos_totales_y_pesos_visibles(qapp):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        tabla = panel.tabla_matriz_pesos
        n = len(servicio.grafo.nodos())
        assert tabla.rowCount() == n + 1
        assert tabla.columnCount() == n + 1
        assert tabla.horizontalHeaderItem(n).text() == "Σ"
        assert tabla.verticalHeaderItem(n).text() == "Σ"

        # Las celdas del bloque siguen mostrando los pesos.
        assert tabla.item(0, 2).text() == "12.5"  # B01 -> C01
        assert tabla.item(0, 3).text() == "18"    # B01 -> C02
        assert tabla.item(2, 0).text() == "12.5"  # C01 -> B01

        # Los totales Σ son sumas de los pesos de la matriz.
        assert [tabla.item(i, n).text() for i in range(n)] == [
            "30.5", "14", "28.5", "32.8", "0", "0", "0"
        ]
        assert [tabla.item(n, j).text() for j in range(n)] == [
            "12.5", "14", "12.5", "32", "6.2", "17.3", "11.3"
        ]
        assert tabla.item(0, n).text() == "30.5"
        assert tabla.item(n, 0).text() == "12.5"
        assert tabla.item(n, n).text() == "105.8"

        celdas_totales = (
            [(i, n) for i in range(n)]
            + [(n, j) for j in range(n)]
        )
        for i, j in celdas_totales:
            celda = tabla.item(i, j)
            assert celda.font().bold()
            assert int(celda.textAlignment()) == int(Qt.AlignmentFlag.AlignCenter)
            assert celda.background().color().name() == "#e3edf7"
            assert not (celda.flags() & Qt.ItemFlag.ItemIsEditable)
            assert not (celda.flags() & Qt.ItemFlag.ItemIsSelectable)
            assert celda.toolTip() == ""

        esquina = tabla.item(n, n)
        assert esquina.font().bold()
        assert int(esquina.textAlignment()) == int(Qt.AlignmentFlag.AlignCenter)
        assert esquina.background().color().name() == "#c9ddf0"
        assert not (esquina.flags() & Qt.ItemFlag.ItemIsEditable)
        assert not (esquina.flags() & Qt.ItemFlag.ItemIsSelectable)
        assert esquina.toolTip() == ""
        assert tabla.horizontalHeaderItem(n).toolTip() == ""
        assert tabla.verticalHeaderItem(n).toolTip() == ""
    finally:
        panel.close()


@pytest.mark.parametrize("algoritmo", [0, 1])
def test_panel_mst_totales_no_se_resaltan_ni_cambian(
    qapp, monkeypatch, algoritmo
):
    servicio = _servicio("base")
    panel = _panel(servicio)
    qapp.processEvents()
    try:
        monkeypatch.setattr(panel, "_confirmar_red_dirigida", lambda: True)
        panel.chk_troncal.setChecked(False)
        panel.combo_algoritmo.setCurrentIndex(algoritmo)
        if panel.combo_origen.count():
            panel.combo_origen.setCurrentText("B01")
        qapp.processEvents()

        tabla = panel.tabla_matriz_pesos
        n = len(servicio.grafo.nodos())

        def _foto_totales():
            celdas = (
                [(i, n) for i in range(n)]
                + [(n, j) for j in range(n)]
                + [(n, n)]
            )
            return [
                (
                    tabla.item(i, j).text(),
                    tabla.item(i, j).font().bold(),
                    tabla.item(i, j).background().color().name(),
                    tabla.item(i, j).toolTip(),
                )
                for i, j in celdas
            ]

        antes = _foto_totales()
        panel.btn_calcular.click()
        qapp.processEvents()
        assert _foto_totales() == antes

        panel.btn_siguiente.click()
        qapp.processEvents()
        assert _foto_totales() == antes

        panel.btn_ver_completo.click()
        qapp.processEvents()
        assert _foto_totales() == antes
        assert _contar_celdas_resaltadas(tabla) == 8

        panel.btn_reiniciar.click()
        qapp.processEvents()
        assert _foto_totales() == antes

        for i in range(n):
            assert tabla.item(i, n).background().color().name() != "#d9f2e6"
            assert tabla.item(n, i).background().color().name() != "#d9f2e6"
        assert tabla.item(n, n).background().color().name() != "#d9f2e6"
    finally:
        panel.close()
