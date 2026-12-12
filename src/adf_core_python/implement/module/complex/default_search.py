from typing import Optional, cast

from rcrscore.entities import Building, Entity, EntityID, Refuge

from adf_core_python.core.agent.communication.message_manager import MessageManager
from adf_core_python.core.agent.develop.develop_data import DevelopData
from adf_core_python.core.agent.info.agent_info import AgentInfo
from adf_core_python.core.agent.info.scenario_info import ScenarioInfo
from adf_core_python.core.agent.info.world_info import WorldInfo
from adf_core_python.core.agent.module.module_manager import ModuleManager
from adf_core_python.core.component.module.algorithm.clustering import Clustering
from adf_core_python.core.component.module.algorithm.path_planning import PathPlanning
from adf_core_python.core.component.module.complex.search import Search
from adf_core_python.core.logger.logger import get_agent_logger
from adf_core_python.implement.module.algorithm.dijkstra_path_planning import (
  DijkstraPathPlanning,
)


class DefaultSearch(Search):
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

    self._unreached_building_ids: set[EntityID] = set()
    self._result: Optional[EntityID] = None

    self._clustering: Clustering = cast(
      Clustering,
      module_manager.get_module(
        "DefaultSearch.Clustering",
        "adf_core_python.implement.module.algorithm.k_means_clustering.KMeansClustering",
      ),
    )

    self._path_planning: PathPlanning = cast(
      PathPlanning,
      module_manager.get_module(
        "DefaultSearch.PathPlanning",
        "adf_core_python.implement.module.algorithm.dijkstra_path_planning.DijkstraPathPlanning",
      ),
    )

    self._logger = get_agent_logger(
      f"{self.__class__.__module__}.{self.__class__.__qualname__}",
      self._agent_info,
    )

    self.register_sub_module(self._clustering)
    self.register_sub_module(self._path_planning)

  def update_info(self, message_manager: MessageManager) -> Search:
    super().update_info(message_manager)
    if self.get_count_update_info() > 1:
      return self

    self._logger.debug(
      f"unreached_building_ids: {[str(id) for id in self._unreached_building_ids]}"
    )

    searched_building_id = self._agent_info.get_position_entity_id()
    if searched_building_id is not None:
      self._unreached_building_ids.discard(searched_building_id)

    if len(self._unreached_building_ids) == 0:
      self._unreached_building_ids = self._get_search_targets()

    return self

  def calculate(self) -> Search:
    position = self._agent_info.get_position_entity_id()
    if position is None or not self._unreached_building_ids:
      self._result = None
      return self

    if isinstance(self._path_planning, DijkstraPathPlanning):
      path = self._path_planning.get_path_to_multiple_destinations(
        position, self._unreached_building_ids
      )
      self._result = path[-1] if path else None
      return self

    # A* など複数目的地の探索が未実装のモジュールでは従来の距離比較を使う。
    nearest_building_id: Optional[EntityID] = None
    nearest_distance = float("inf")
    for building_id in self._unreached_building_ids:
      distance = self._path_planning.get_distance(position, building_id)
      if distance < nearest_distance:
        nearest_building_id = building_id
        nearest_distance = distance
    self._result = nearest_building_id
    return self

  def get_target_entity_id(self) -> Optional[EntityID]:
    return self._result

  def _get_search_targets(self) -> set[EntityID]:
    cluster_index: int = self._clustering.get_cluster_index(
      self._agent_info.get_entity_id()
    )
    cluster_entities: list[Entity] = self._clustering.get_cluster_entities(
      cluster_index
    )
    building_entity_ids: list[EntityID] = [
      entity.get_entity_id()
      for entity in cluster_entities
      if isinstance(entity, Building) and not isinstance(entity, Refuge)
    ]

    return set(building_entity_ids)
