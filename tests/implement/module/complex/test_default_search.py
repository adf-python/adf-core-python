from unittest.mock import Mock, patch

import pytest
from rcrscore.entities import EntityID, Road

from adf_core_python.core.component.module.algorithm.path_planning import PathPlanning

from adf_core_python.implement.module.algorithm.a_star_path_planning import (
  AStarPathPlanning,
)
from adf_core_python.implement.module.algorithm.dijkstra_path_planning import (
  DijkstraPathPlanning,
)
from adf_core_python.implement.module.complex.default_search import DefaultSearch


def make_search(position: EntityID | None, planner: PathPlanning) -> DefaultSearch:
  agent = Mock()
  agent.get_position_entity_id.return_value = position
  manager = Mock()
  manager.get_module.side_effect = [Mock(), planner]
  return DefaultSearch(agent, Mock(), Mock(), manager, Mock())


@pytest.mark.parametrize("planner_type", [DijkstraPathPlanning, AStarPathPlanning])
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
  planner_type: type[PathPlanning],
  position: int | None,
  targets: list[int],
  expected: int | None,
) -> None:
  start, far, via, near, isolated = map(EntityID, range(1, 6))
  weights = {(start, far): 10, (start, via): 1, (via, near): 2}
  roads = []
  for node in (start, far, via, near, isolated):
    road = Mock(spec=Road)
    road.get_entity_id.return_value = node
    road.get_neighbors.return_value = [v for u, v in weights if u == node]
    roads.append(road)
  world = Mock()
  world.get_entities_of_types.return_value = roads
  positions = {start: 0, far: 10, via: 1, near: 3, isolated: 2}
  world.get_distance.side_effect = lambda entity_id1, entity_id2: abs(
    positions[entity_id1] - positions[entity_id2]
  )
  planner = planner_type(Mock(), world, Mock(), Mock(), Mock())
  search = make_search(EntityID(position) if position is not None else None, planner)
  search._unreached_building_ids = set(map(EntityID, targets))
  search._result = far
  with (
    patch.object(
      planner,
      "get_path_to_multiple_destinations",
      wraps=planner.get_path_to_multiple_destinations,
    ) as multi,
    patch.object(planner, "get_distance") as distance,
  ):
    search.calculate()
    if position is not None and targets:
      multi.assert_called_once_with(EntityID(position), set(map(EntityID, targets)))
    else:
      multi.assert_not_called()
    distance.assert_not_called()
  assert search.get_target_entity_id() == (
    EntityID(expected) if expected is not None else None
  )


class LegacyPlanner(PathPlanning):
  def get_path_to_multiple_destinations(
    self, from_entity_id: EntityID, destination_entity_ids: set[EntityID]
  ) -> list[EntityID]:
    return []

  def get_path(
    self, from_entity_id: EntityID, to_entity_id: EntityID
  ) -> list[EntityID]:
    return []

  def get_distance(self, from_entity_id: EntityID, to_entity_id: EntityID) -> float:
    return {EntityID(2): 1, EntityID(3): 5}.get(to_entity_id, float("inf"))

  def calculate(self) -> PathPlanning:
    return self


def test_legacy_planner_with_empty_multi_destination_stub() -> None:
  start, near, far, isolated = map(EntityID, range(1, 5))
  planner = LegacyPlanner(Mock(), Mock(), Mock(), Mock(), Mock())
  search = make_search(start, planner)
  search._unreached_building_ids = {near, far, isolated}
  search.calculate()
  assert search.get_target_entity_id() == near
  search._unreached_building_ids = {isolated}
  search.calculate()
  assert search.get_target_entity_id() is None


def test_a_star_reconstructs_multi_destination_path() -> None:
  start, via, goal, far = map(EntityID, range(1, 5))
  world = Mock()
  world.get_entities_of_types.return_value = []
  planner = AStarPathPlanning(Mock(), world, Mock(), Mock(), Mock())
  planner._graph = {start: {via, far}, via: {goal}, goal: set(), far: set()}
  world.get_distance.side_effect = lambda u, v: 5 if v == far else 1
  assert planner.get_path_to_multiple_destinations(start, {goal, far}) == [
    start,
    via,
    goal,
  ]
  assert planner.get_path_to_multiple_destinations(start, set()) == []
  assert planner.get_path(start, far) == [start, far]


def test_multi_goal_a_star_skips_a_dead_end_away_from_both_targets() -> None:
  start, detour, via, goal, far = map(EntityID, range(1, 6))
  positions = {start: 0, detour: -1, via: 2, goal: 3, far: 5}
  world = Mock()
  world.get_entities_of_types.return_value = []
  world.get_distance.side_effect = lambda u, v: abs(positions[u] - positions[v])
  planner = AStarPathPlanning(Mock(), world, Mock(), Mock(), Mock())
  planner._graph = {
    start: {detour, via, far},
    detour: {start},
    via: {goal},
    goal: set(),
    far: set(),
  }
  with patch.object(planner, "_neighbors", wraps=planner._neighbors) as expand:
    path = planner.get_path_to_multiple_destinations(start, {goal, far})

  assert path == [start, via, goal]
  assert [call.args[0] for call in expand.call_args_list] == [start, via]
