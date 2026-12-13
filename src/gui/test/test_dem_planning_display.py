from gui.app.dem_planning_display import DemPlanningDisplay
import pytest


def test_empty_invalidation_does_not_replace_planning_status():
    display = DemPlanningDisplay()
    display.planning()
    display.receive_path(0)
    assert display.status() == ('DEM: calculando ruta…', '#8a5a00')


def test_path_and_ready_can_arrive_in_either_order():
    for path_first in (False, True):
        display = DemPlanningDisplay()
        display.planning()
        if path_first:
            display.receive_path(90)
            assert display.status()[0] == 'DEM: calculando ruta…'
            display.receive_state('READY')
        else:
            display.receive_state('READY')
            assert display.status()[0] == 'DEM: ruta lista'
            display.receive_path(90)
        assert display.status() == ('DEM: ruta 90 pts', '#187a37')


def test_empty_or_delayed_path_does_not_hide_failure():
    display = DemPlanningDisplay()
    display.receive_state('FAILED', 'No admissible approach')
    for point_count in (0, 90):
        display.receive_path(point_count)
        assert display.status() == ('DEM: sin ruta segura', '#b42318')
        assert display.error == 'No admissible approach'


def test_provisional_intention_does_not_display_old_route_as_ready():
    display = DemPlanningDisplay('READY', 90)
    display.receive_state('PROVISIONAL', 'No admissible approach')
    display.receive_path(90)
    assert display.status() == ('DEM: intención provisional, ruta no validada', '#8a5a00')
    assert display.error == 'No admissible approach'


def test_new_goal_resets_route_count_and_error():
    display = DemPlanningDisplay('FAILED', 90, 'Old failure')
    display.planning()
    assert display.point_count == 0
    assert display.error == ''
    display.receive_state('READY')
    assert display.status()[0] == 'DEM: ruta lista'


@pytest.mark.parametrize(('error', 'label'), [
    ('No terrain-feasible path: the goal has no admissible approach: support residual 0.1250 m > limit 0.1000 m',
     'DEM: apoyo irregular (destino)'),
    ('No terrain-feasible path: the goal has no admissible approach: support step 0.1700 m >= limit 0.1500 m',
     'DEM: escalón excesivo (destino)'),
    ('No terrain-feasible path: the goal has no admissible approach: goal cost reaches the hard blocking threshold 100',
     'DEM: obstáculo (destino)'),
    ('The goal lies on unknown terrain', 'DEM: terreno sin datos (destino)'),
    ('No terrain-feasible path: the goal has no admissible approach', 'DEM: sin acceso admisible (destino)'),
])
def test_failure_identifies_the_constraint_without_losing_details(error, label):
    display = DemPlanningDisplay()
    display.receive_state('FAILED', error)
    assert display.status() == (label, '#b42318')
    assert display.error == error
