from __future__ import annotations

from collections.abc import Iterable

from rcrscore.entities import Area, Building, EntityID, Road

from adf_core_python.core.agent.develop.develop_data import DevelopData
from adf_core_python.core.agent.info.agent_info import AgentInfo
from adf_core_python.core.agent.info.scenario_info import ScenarioInfo
from adf_core_python.core.agent.info.world_info import WorldInfo
from adf_core_python.core.agent.module.module_manager import ModuleManager
from adf_core_python.core.component.module.algorithm.path_planning import PathPlanning
from adf_core_python.implement.module.algorithm._shortest_path import shortest_path


class DijkstraPathPlanning(PathPlanning):
  supports_multiple_destinations = True

  def __init__(
    self,
    agent_info: AgentInfo,
    world_info: WorldInfo,
    scenario_info: ScenarioInfo,
    module_manager: ModuleManager,
    develop_data: DevelopData,
  ) -> None:
    super().__init__(
      agent_info, world_info, scenario_info, module_manager, develop_data
    )
    self.graph: dict[EntityID, list[tuple[EntityID, float]]] = {}
    # グラフの構築
    for area in self._world_info.get_entities_of_types([Road, Building]):
      if not isinstance(area, Area):
        continue
      if (neighbors := area.get_neighbors()) is None:
        continue
      area_id = area.get_entity_id()
      self.graph[area_id] = [
        (
          neighbor,
          self._world_info.get_distance(area_id, entity_id2=neighbor),
        )
        for neighbor in neighbors
        if neighbor.get_value() != 0
      ]

  def calculate(self) -> PathPlanning:
    return self

  def get_path(
    self, from_entity_id: EntityID, to_entity_id: EntityID
  ) -> list[EntityID]:
    path, _ = self._shortest_path(from_entity_id, {to_entity_id})
    return path

  def get_path_to_multiple_destinations(
    self, from_entity_id: EntityID, destination_entity_ids: set[EntityID]
  ) -> list[EntityID]:
    path, _ = self._shortest_path(from_entity_id, destination_entity_ids)
    return path

  def is_goal(self, entity_id: EntityID, target_ids: set[EntityID]) -> bool:
    return entity_id in target_ids

  def get_distance(self, from_entity_id: EntityID, to_entity_id: EntityID) -> float:
    _, distance = self._shortest_path(from_entity_id, {to_entity_id})
    return distance

  def _shortest_path(
    self, source: EntityID, targets: set[EntityID]
  ) -> tuple[list[EntityID], float]:
    if source not in self.graph:
      return [], float("inf")

    return shortest_path(source, targets, self._neighbors)

  def _neighbors(self, node: EntityID) -> Iterable[tuple[EntityID, float]]:
    for neighbor, weight in self.graph[node]:
      if neighbor in self.graph:
        yield neighbor, weight
