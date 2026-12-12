from unittest.mock import Mock, patch

import pytest
from rcrscore.entities import EntityID

from adf_core_python.implement.module.algorithm.a_star_path_planning import (
  AStarPathPlanning,
)
from adf_core_python.implement.module.algorithm.dijkstra_path_planning import (
  DijkstraPathPlanning,
)
from adf_core_python.implement.module.complex.default_search import DefaultSearch


def make_search(
  position: EntityID | None, planner: DijkstraPathPlanning | AStarPathPlanning
) -> DefaultSearch:
  agent = Mock()
  agent.get_position_entity_id.return_value = position
  manager = Mock()
  manager.get_module.side_effect = [Mock(), planner]
  return DefaultSearch(agent, Mock(), Mock(), manager, Mock())


@pytest.mark.parametrize(
  ("position", "targets", "expected"),
  [
    (1, [], None),
    (None, [2], None),
    (1, [5], None),
    (1, [1, 2], 1),
    (1, [2, 4, 5], 4),
  ],
)
def test_nearest_reachable_building(
  position: int | None, targets: list[int], expected: int | None
) -> None:
  start, far, via, near, isolated = map(EntityID, range(1, 6))
  world = Mock()
  world.get_entities_of_types.return_value = []
  planner = DijkstraPathPlanning(Mock(), world, Mock(), Mock(), Mock())
  planner.graph = {
    start: [(far, 10), (via, 1)],
    via: [(near, 2)],
    far: [],
    near: [],
    isolated: [],
  }
  search = make_search(EntityID(position) if position is not None else None, planner)
  search._unreached_building_ids = set(map(EntityID, targets))
  search._result = far
  with patch.object(
    planner, "_shortest_path", wraps=planner._shortest_path
  ) as shortest:
    search.calculate()
    assert shortest.call_count == int(position is not None and bool(targets))
  assert search.get_target_entity_id() == (
    EntityID(expected) if expected is not None else None
  )


def test_explicit_a_star_uses_distances() -> None:
  start, near, far = map(EntityID, range(1, 4))
  planner = Mock(spec=AStarPathPlanning)
  planner.get_path_to_multiple_destinations.return_value = []
  planner.get_distance.side_effect = lambda source, target: 1 if target == near else 5
  search = make_search(start, planner)
  search._unreached_building_ids = {near, far}
  search.calculate()
  assert search.get_target_entity_id() == near
