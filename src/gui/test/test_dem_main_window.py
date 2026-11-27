from unittest.mock import Mock
import json

from PySide6.QtWidgets import QApplication, QWidget

from gui.app import main_window


def test_main_window_initializes_planning_display_and_sends_dem_goal(monkeypatch):
    application = QApplication.instance() or QApplication([])
    monkeypatch.setattr(main_window, 'QWebEngineView', QWidget)
    monkeypatch.setattr(main_window.MainWindow, '_init_map', lambda self: None)
    monkeypatch.setattr(main_window.MainWindow, '_build_tab_video', lambda self: None)
    monkeypatch.setattr(main_window.MainWindow, '_build_tab_fsm_debug', lambda self: None)
    window = main_window.MainWindow(defer_ros_start=True)
    try:
        window._on_dem_coverage_status('DEM: cobertura disponible', True)
        assert window.lbl_dem_status.text() == 'DEM: cobertura disponible'

        window.mission_tab._planned = [(36.7164192, -4.4893259)]
        ros = Mock()
        window._ros = ros
        window.btn_plan_dem.click()
        ros.send_dem_goal.assert_called_once_with(36.7164192, -4.4893259)
        assert window.lbl_dem_status.text() == 'DEM: calculando ruta…'

        window._js_call = Mock()
        window._on_dem_path_received([])
        window._on_dem_coverage_status('DEM: sin posición', False)
        assert window.lbl_dem_status.text() == 'DEM: calculando ruta…'
        window._on_dem_path_received([[36.7164192, -4.4893259]])
        window._on_dem_planning_status_received({'state': 'READY'})
        assert window.lbl_dem_status.text() == 'DEM: ruta 1 pts'
    finally:
        window._ros = None
        window.deleteLater()
        application.sendPostedEvents()


def test_exploration_area_requires_matching_axes_and_displays_ros_status(monkeypatch):
    application = QApplication.instance() or QApplication([])
    monkeypatch.setattr(main_window, 'QWebEngineView', QWidget)
    monkeypatch.setattr(main_window.MainWindow, '_init_map', lambda self: None)
    monkeypatch.setattr(main_window.MainWindow, '_build_tab_video', lambda self: None)
    monkeypatch.setattr(main_window.MainWindow, '_build_tab_fsm_debug', lambda self: None)
    window = main_window.MainWindow(defer_ros_start=True)
    try:
        window._ros = Mock()
        window._js_call = Mock()
        payload = json.dumps({'mode': 'unity', 'coordinates': [[0, 0], [1, 0], [1, 1]]})
        window.control_tab.chk_exploration_unity.setChecked(True)
        window._ros.send_exploration_area.assert_called_once_with('{"clear":true}')
        window._ros.send_exploration_area.reset_mock()
        window._on_exploration_area(payload)
        window._ros.send_exploration_area.assert_not_called()
        assert 'selectores' in window.lbl_exploration_status.text()
        window._simulation_axes_enabled = True
        window._on_exploration_area(payload)
        window._ros.send_exploration_area.assert_called_once_with(payload)
        window._on_exploration_status(json.dumps({'state': 'ERROR', 'detail': 'alineación sin verificar'}))
        assert 'alineación sin verificar' in window.lbl_exploration_status.text()
        window._on_exploration_area('[]')
        assert 'inválida' in window.lbl_exploration_status.text()
    finally:
        window._ros = None
        window.deleteLater()
        application.sendPostedEvents()


def test_exploration_vertices_are_separate_from_mission_and_cleared(monkeypatch):
    application = QApplication.instance() or QApplication([])
    monkeypatch.setattr(main_window, 'QWebEngineView', QWidget)
    monkeypatch.setattr(main_window.MainWindow, '_init_map', lambda self: None)
    monkeypatch.setattr(main_window.MainWindow, '_build_tab_video', lambda self: None)
    monkeypatch.setattr(main_window.MainWindow, '_build_tab_fsm_debug', lambda self: None)
    window = main_window.MainWindow(defer_ros_start=True)
    try:
        window.mission_tab._planned = [(36.7, -4.4)]
        window.mission_tab._refresh_table()
        window.mission_tab._apply_table_refresh()
        window._on_map_layer_changed('exploration')
        assert window.mission_tab.point_tables.currentIndex() == 1
        payload = json.dumps({
            'mode': 'unity',
            'coordinates': [[-4.4893259, 36.7164192], [-4.48, 36.71], [-4.47, 36.72]],
        })
        window._on_exploration_area(payload)
        table = window.mission_tab.exploration_table
        assert table.rowCount() == 3
        assert [table.item(0, column).text() for column in range(3)] == [
            '1', '36.7164192', '-4.4893259',
        ]
        assert window.mission_tab._planned == [(36.7, -4.4)]
        assert 'ROS no conectado' in window.lbl_exploration_status.text()
        window._on_exploration_area(json.dumps({'coordinates': [[0, 0], [1, 0], [999, 1]]}))
        assert 'inválida' in window.lbl_exploration_status.text()
        assert table.rowCount() == 3
        window._on_map_layer_changed('other')
        assert window.mission_tab.point_tables.currentIndex() == 0
        assert window.mission_tab.tbl.rowCount() == 1
        window._on_exploration_area('{"clear": true}')
        assert table.rowCount() == 0
    finally:
        window.deleteLater()
        application.sendPostedEvents()
