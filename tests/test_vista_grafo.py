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
from gui.vista_grafo import VistaGrafo, _clave_par

RAIZ = Path(__file__).resolve().parent.parent
DATASETS = ("base", "aislado", "desconexo", "ciclos")
MODOS = ("automatico", "dirigido", "no_dirigido")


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


def _seleccionar_modo(vista, modo, qapp):
    indice = vista.combo_aristas.findData(modo)
    assert indice >= 0
    vista.combo_aristas.setCurrentIndex(indice)
    qapp.processEvents()
    assert vista._modo_aristas == modo


def _assert_aristas_vivas(vista, anteriores=()):
    actuales = {id(a) for a in vista._aristas_items}
    for arista in vista._aristas_items:
        assert arista.scene() is vista._escena
    for arista in vista._arista_dir.values():
        assert id(arista) in actuales
        assert arista.scene() is vista._escena
    for item in vista._nodos_items.values():
        for arista in item.aristas:
            assert id(arista) in actuales
            assert arista.scene() is vista._escena
    for viejo in anteriores:
        assert id(viejo) not in actuales
        assert viejo.scene() is not vista._escena


@pytest.mark.parametrize("nombre", DATASETS)
def test_dibujar_datasets_y_llamar_a_todos_los_metodos(qapp, nombre):
    grafo = _cargar(nombre)
    vista = _nueva_vista(qapp, grafo)
    try:
        assert len(vista._nodos_items) == grafo.num_nodos()
        aristas = grafo.aristas()
        # En Automático (modo por defecto) las aristas simétricas se colapsan
        # en una línea por par no ordenado.
        pares = {_clave_par(o, d) for o, d, *_ in aristas}
        assert len(vista._aristas_items) == len(pares)
        # En Dirigido hay exactamente una línea por arista dirigida.
        # num_aristas() cuenta todas las aristas (activas e inactivas), y la
        # casilla "Inactivas" está marcada al cargar la red.
        assert grafo.num_aristas() == len(grafo.aristas())
        _seleccionar_modo(vista, "dirigido", qapp)
        assert vista.chk_inactivas.isChecked()
        assert len(vista._aristas_items) == grafo.num_aristas()
        assert sum(1 for a in vista._aristas_items if a.isVisible()) == grafo.num_aristas()
        _seleccionar_modo(vista, "automatico", qapp)
        nodos = grafo.nodos()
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


def test_automatico_colapsa_solo_pares_simetricos_en_base(qapp):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        assert vista._modo_aristas == "automatico"
        pares = {_clave_par(o, d) for o, d, *_ in grafo.aristas()}
        assert len(pares) == 8
        assert len(vista._aristas_items) == 8

        for principal, inversa in (("B01", "C01"), ("C02", "B02")):
            linea = vista._arista_dir[(principal, inversa)]
            assert linea is vista._arista_dir[(inversa, principal)]
            assert linea.simetrica
            assert not linea._puede_flecha
            assert not linea._mostrar_flechas
            assert linea._arrow.isEmpty()
            assert abs(linea.curva) < 1e-6
            assert len(linea._label_lineas) == 1
            tooltip = linea.toolTip()
            assert {linea.origen_id, linea.destino_id} == {principal, inversa}
            assert f"{linea.origen_id} <-> {linea.destino_id}" in tooltip
            assert f"Origen: {linea.origen_id}" in tooltip
            assert f"Destino: {linea.destino_id}" in tooltip
            assert "Costo:" in tooltip
            assert "Capacidad:" in tooltip
            assert "Estado: activa" in tooltip

        # Las demás aristas activas dirigidas continúan con flecha.
        for origen, destino in (
            ("B01", "C02"),
            ("C01", "P01"),
            ("C01", "P02"),
            ("C02", "P02"),
            ("C02", "P03"),
        ):
            linea = vista._arista_dir[(origen, destino)]
            assert not linea.simetrica
            assert linea._mostrar_flechas
            assert not linea._arrow.isEmpty()
            assert len(linea._label_lineas) == 1
        assert sum(1 for a in vista._aristas_items if not a._arrow.isEmpty()) == 6

        inactiva = vista._arista_dir[("P01", "P02")]
        assert not inactiva.activa
        assert not inactiva.simetrica
        assert not inactiva._arrow.isEmpty()
    finally:
        vista.close()


def test_aristas_no_dirigida_automatico_una_linea_por_par_sin_flechas(qapp):
    ruta_nd = RAIZ / "data" / "base" / "aristas_no_dirigida.csv"
    if not ruta_nd.exists():
        pytest.skip("No existe data/base/aristas_no_dirigida.csv")
    grafo = cargador.cargar_csv(
        str(RAIZ / "data" / "base" / "nodos.csv"), str(ruta_nd)
    )
    assert grafo.num_aristas() == len(grafo.aristas()) == 16
    vista = _nueva_vista(qapp, grafo)
    try:
        pares = {_clave_par(o, d) for o, d, *_ in grafo.aristas()}
        assert len(pares) == 8
        assert len(vista._aristas_items) == len(pares)
        assert {a.clave for a in vista._aristas_items} == pares
        assert all(a.simetrica for a in vista._aristas_items)
        assert all(a._arrow.isEmpty() for a in vista._aristas_items)
        assert all(not a._mostrar_flechas for a in vista._aristas_items)
        assert all(abs(a.curva) < 1e-6 for a in vista._aristas_items)
        assert all(len(a._label_lineas) == 1 for a in vista._aristas_items)
        assert all("<->" in a.toolTip() for a in vista._aristas_items)

        inactiva = vista._arista_dir[("P01", "P02")]
        assert inactiva is vista._arista_dir[("P02", "P01")]
        assert not inactiva.activa
        assert inactiva._arrow.isEmpty()
    finally:
        vista.close()


def test_dirigido_dibuja_una_linea_por_arista_y_respeta_inactivas(qapp):
    grafo = _cargar("base")
    # num_aristas() cuenta todas las aristas dirigidas (activas e inactivas).
    assert grafo.num_aristas() == len(grafo.aristas()) == 10
    assert sum(1 for a in grafo.aristas() if a[4]) == 9
    vista = _nueva_vista(qapp, grafo)
    try:
        _seleccionar_modo(vista, "dirigido", qapp)
        assert len(vista._aristas_items) == grafo.num_aristas()
        assert vista.chk_inactivas.isChecked()
        assert sum(1 for a in vista._aristas_items if a.isVisible()) == 10

        vista.chk_inactivas.setChecked(False)
        qapp.processEvents()
        assert sum(1 for a in vista._aristas_items if a.isVisible()) == 9
        assert not vista._arista_dir[("P01", "P02")].isVisible()

        ida = vista._arista_dir[("B01", "C01")]
        vuelta = vista._arista_dir[("C01", "B01")]
        assert ida is not vuelta
        assert ida._mostrar_flechas and vuelta._mostrar_flechas
        assert not ida._arrow.isEmpty() and not vuelta._arrow.isEmpty()
        assert abs(ida.curva) > 1e-6 and abs(vuelta.curva) > 1e-6
    finally:
        vista.close()


@pytest.mark.parametrize("modo", MODOS)
def test_pintar_mst_siempre_recto_sin_flechas_ni_curvas(qapp, modo):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        _seleccionar_modo(vista, modo, qapp)
        vista.pintar_mst(
            [("B01", "C01", 12.5), ("B02", "C02", 14.0)],
            [("B01", "C02", 18.0)],
        )
        qapp.processEvents()
        claves = [a.clave for a in vista._aristas_items]
        assert len(claves) == len(set(claves))
        assert all(a._arrow.isEmpty() for a in vista._aristas_items)
        assert all(not a._mostrar_flechas for a in vista._aristas_items)
        assert all(abs(a.curva) < 1e-6 for a in vista._aristas_items)
        assert vista._arista_dir[("B01", "C01")] is vista._arista_dir[("C01", "B01")]
        assert vista._arista_dir[("B01", "C01")]._estilo == "mst"
        assert vista._arista_dir[("B01", "C02")]._estilo == "rechazada"
        assert vista._arista_dir[("B01", "C02")]._arrow.isEmpty()

        otro_modo = MODOS[(MODOS.index(modo) + 1) % len(MODOS)]
        _seleccionar_modo(vista, otro_modo, qapp)
        claves = [a.clave for a in vista._aristas_items]
        assert len(claves) == len(set(claves))
        assert all(a._arrow.isEmpty() for a in vista._aristas_items)
        assert all(abs(a.curva) < 1e-6 for a in vista._aristas_items)
        assert vista._arista_dir[("B01", "C01")]._estilo == "mst"
    finally:
        vista.close()


@pytest.mark.parametrize("nombre", DATASETS)
@pytest.mark.parametrize("modo", MODOS)
def test_dibujar_datasets_en_los_tres_modos(qapp, nombre, modo):
    grafo = _cargar(nombre)
    vista = VistaGrafo()
    vista.resize(900, 650)
    vista.show()
    try:
        indice = vista.combo_aristas.findData(modo)
        assert indice >= 0
        vista.combo_aristas.setCurrentIndex(indice)
        vista.dibujar(grafo)
        qapp.processEvents()
        assert vista._modo_aristas == modo
        assert len(vista._nodos_items) == grafo.num_nodos()
        assert vista._aristas_items
        _assert_aristas_vivas(vista)
    finally:
        vista.close()


def test_cambiar_modo_conserva_posiciones_incluso_movidas(qapp):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        vista._nodos_items["B01"].setPos(QPointF(137.5, 241.25))
        qapp.processEvents()
        antes = {n: QPointF(item.pos()) for n, item in vista._nodos_items.items()}
        for modo in ("dirigido", "no_dirigido", "automatico", "dirigido"):
            _seleccionar_modo(vista, modo, qapp)
            actuales = {
                n: QPointF(item.pos()) for n, item in vista._nodos_items.items()
            }
            assert set(actuales) == set(antes)
            for nodo in antes:
                assert actuales[nodo].x() == pytest.approx(antes[nodo].x())
                assert actuales[nodo].y() == pytest.approx(antes[nodo].y())
    finally:
        vista.close()


def test_modo_no_dirigido_muestra_menor_costo_y_tooltip_lista_ambos(qapp):
    g = Grafo()
    g.agregar_nodo("A", "A", "bodega")
    g.agregar_nodo("B", "B", "centro")
    g.agregar_arista("A", "B", 5.0, 10, True)
    g.agregar_arista("B", "A", 3.0, 20, True)
    vista = _nueva_vista(qapp, g)
    try:
        assert len(vista._aristas_items) == 2
        ida = vista._arista_dir[("A", "B")]
        vuelta = vista._arista_dir[("B", "A")]
        assert ida is not vuelta
        assert not ida._arrow.isEmpty() and not vuelta._arrow.isEmpty()
        assert abs(ida.curva) > 1e-6 and abs(vuelta.curva) > 1e-6
        assert ida._label_lineas == ["5"]
        assert vuelta._label_lineas == ["3"]

        _seleccionar_modo(vista, "no_dirigido", qapp)
        assert len(vista._aristas_items) == 1
        linea = vista._aristas_items[0]
        assert vista._arista_dir[("A", "B")] is linea
        assert vista._arista_dir[("B", "A")] is linea
        assert linea._arrow.isEmpty()
        assert abs(linea.curva) < 1e-6
        assert linea._label_lineas == ["3"]
        tooltip = linea.toolTip()
        assert "A <-> B" in tooltip
        assert "A -> B" in tooltip and "B -> A" in tooltip
        assert "Costo: 5" in tooltip and "Costo: 3" in tooltip
        assert "Capacidad: 10" in tooltip and "Capacidad: 20" in tooltip
    finally:
        vista.close()


def test_automatico_no_colapsa_si_cambia_solo_la_capacidad(qapp):
    g = Grafo()
    g.agregar_nodo("A", "A", "bodega")
    g.agregar_nodo("B", "B", "centro")
    g.agregar_arista("A", "B", 4.0, 10, True)
    g.agregar_arista("B", "A", 4.0, 20, True)
    vista = _nueva_vista(qapp, g)
    try:
        assert len(vista._aristas_items) == 2
        for sentidos in (("A", "B"), ("B", "A")):
            linea = vista._arista_dir[sentidos]
            assert not linea.simetrica
            assert not linea._arrow.isEmpty()
            assert abs(linea.curva) > 1e-6
        assert vista._arista_dir[("A", "B")].toolTip().endswith("Capacidad: 10\nEstado: activa")
        assert vista._arista_dir[("B", "A")].toolTip().endswith("Capacidad: 20\nEstado: activa")
    finally:
        vista.close()


@pytest.mark.parametrize(
    "accion", ["ruta", "aristas", "bfs", "dfs", "mst"]
)
def test_cambiar_modo_rejuega_el_ultimo_resaltado(qapp, accion):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        if accion == "ruta":
            vista.resaltar_ruta(["B01", "C01", "P01"])
        elif accion == "aristas":
            vista.resaltar_aristas([("B01", "C02")])
        elif accion == "bfs":
            recorrido = {
                "B01": (None, 0),
                "C01": ("B01", 1),
                "P01": ("C01", 2),
            }
            vista.pintar_recorrido_bfs(
                "B01", "P01", recorrido, ["B01", "C01", "P01"]
            )
        elif accion == "dfs":
            vista.pintar_recorrido_dfs(
                "B01",
                {"B01": 1, "C01": 2, "P01": 3},
                [("B01", "C01"), ("C01", "P01")],
            )
        else:
            vista.pintar_mst(
                [("B01", "C01", 12.5)], [("B01", "C02", 18.0)]
            )
        qapp.processEvents()
        viejos = list(vista._aristas_items)

        if accion == "mst":
            _seleccionar_modo(vista, "dirigido", qapp)
            _assert_aristas_vivas(vista, viejos)
            claves = [a.clave for a in vista._aristas_items]
            assert len(claves) == len(set(claves))
            assert all(a._arrow.isEmpty() for a in vista._aristas_items)
            assert all(abs(a.curva) < 1e-6 for a in vista._aristas_items)
            assert vista._arista_dir[("B01", "C01")]._estilo == "mst"
            assert vista._arista_dir[("B01", "C02")]._estilo == "rechazada"
        else:
            _seleccionar_modo(vista, "no_dirigido", qapp)
            _assert_aristas_vivas(vista, viejos)
            if accion == "ruta":
                assert vista._arista_dir[("B01", "C01")]._estilo == "ruta"
                assert vista._arista_dir[("C01", "P01")]._estilo == "ruta"
                assert vista._nodos_items["B01"].marca_origen
                assert vista._nodos_items["P01"].marca_destino
            elif accion == "aristas":
                assert vista._arista_dir[("B01", "C02")]._estilo == "resaltada"
            elif accion == "bfs":
                assert vista._nodos_items["C01"].insignia == "1"
                assert vista._arista_dir[("B01", "C01")]._estilo == "ruta"
                assert vista._nodos_items["B01"].marca_origen
                assert vista._nodos_items["P01"].marca_destino
            elif accion == "dfs":
                assert vista._nodos_items["C01"].insignia == "2"
                assert vista._arista_dir[("B01", "C01")]._estilo == "dfs"
                assert vista._arista_dir[("C01", "P01")]._estilo == "dfs"
    finally:
        vista.close()


def test_cambiar_modo_si_falla_replay_limpia_resaltado(qapp):
    grafo = _cargar("base")
    vista = _nueva_vista(qapp, grafo)
    try:
        vista.resaltar_ruta(["B01", "C01"])
        assert vista._ultimo_resaltado is not None
        viejos = list(vista._aristas_items)

        def _falla(*args, **kwargs):
            raise RuntimeError("fallo simulado en replay")

        vista.resaltar_ruta = _falla
        _seleccionar_modo(vista, "dirigido", qapp)
        assert vista._ultimo_resaltado is None
        _assert_aristas_vivas(vista, viejos)
        assert all(a._estilo == "base" for a in vista._aristas_items)
        assert all(
            not n.resaltado and not n.en_ruta
            for n in vista._nodos_items.values()
        )
    finally:
        vista.close()
