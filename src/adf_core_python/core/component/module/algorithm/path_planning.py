from __future__ import annotations

from abc import abstractmethod
from typing import TYPE_CHECKING

from adf_core_python.core.component.module.abstract_module import AbstractModule

if TYPE_CHECKING:
  from rcrscore.entities import EntityID

  from adf_core_python.core.agent.communication.message_manager import MessageManager
  from adf_core_python.core.agent.develop.develop_data import DevelopData
  from adf_core_python.core.agent.info.agent_info import AgentInfo
  from adf_core_python.core.agent.info.scenario_info import ScenarioInfo
  from adf_core_python.core.agent.info.world_info import WorldInfo
  from adf_core_python.core.agent.module.module_manager import ModuleManager
  from adf_core_python.core.agent.precompute.precompute_data import PrecomputeData


class PathPlanning(AbstractModule):
  # 旧実装には複数目的地の探索で常に空リストを返すものがあるため、対応時のみ有効にする。
  supports_multiple_destinations = False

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

  @abstractmethod
  def get_path(
    self, from_entity_id: EntityID, to_entity_id: EntityID
  ) -> list[EntityID]:
    pass

  @abstractmethod
  def get_path_to_multiple_destinations(
    self, from_entity_id: EntityID, destination_entity_ids: set[EntityID]
  ) -> list[EntityID]:
    pass

  def get_nearest_destination(
    self, source: EntityID, destinations: set[EntityID]
  ) -> EntityID | None:
    """到達可能な最寄りの目的地を返す。候補がない場合は None を返す。"""
    if not destinations:
      return None
    if self.supports_multiple_destinations:
      path = self.get_path_to_multiple_destinations(source, destinations)
      return path[-1] if path else None

    nearest = None
    best_distance = float("inf")
    for destination in destinations:
      distance = self.get_distance(source, destination)
      if distance < best_distance:
        nearest = destination
        best_distance = distance
    return nearest

  @abstractmethod
  def get_distance(self, from_entity_id: EntityID, to_entity_id: EntityID) -> float:
    pass

  def precompute(self, precompute_data: PrecomputeData) -> PathPlanning:
    super().precompute(precompute_data)
    return self

  def resume(self, precompute_data: PrecomputeData) -> PathPlanning:
    super().resume(precompute_data)
    return self

  def prepare(self) -> PathPlanning:
    super().prepare()
    return self

  def update_info(self, message_manager: MessageManager) -> PathPlanning:
    super().update_info(message_manager)
    return self

  @abstractmethod
  def calculate(self) -> PathPlanning:
    pass
