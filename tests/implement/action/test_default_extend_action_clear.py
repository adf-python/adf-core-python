from unittest.mock import Mock

from rcrscore.entities import Blockade, EntityID, PoliceForce, Road

from adf_core_python.core.agent.action.action import Action
from adf_core_python.core.agent.action.common.action_move import ActionMove
from adf_core_python.core.agent.action.police.action_clear import ActionClear
from adf_core_python.core.agent.action.police.action_clear_area import ActionClearArea
from adf_core_python.implement.action.default_extend_action_clear import (
  DefaultExtendActionClear,
)


def clear_inside_road(apexes: list[int], radius: int = 2000) -> Action | None:
  blockade = Blockade(3)
  blockade.set_apexes(apexes)
  road = Road(2)
  road.set_blockades([EntityID(3)])
  police = PoliceForce(1)
  police.set_position(road.get_entity_id())
  police.set_x(0)
  police.set_y(0)
  action = DefaultExtendActionClear.__new__(DefaultExtendActionClear)
  action.world_info = Mock()
  action.world_info.get_blockades.return_value = {blockade}
  action._clear_distance = 10000
  action._clear_radius = radius
  return action._get_area_clear_action(police, road)


def test_uses_blockade_id_when_clear_area_only_clips_the_vertex() -> None:
  result = clear_inside_road([9999, 0, 14000, 0, 14000, 5000, 9999, 5000])
  assert isinstance(result, ActionClear)
  assert result.blockade.get_entity_id() == EntityID(3)


def test_keeps_geometric_clear_when_it_overlaps_the_blockade() -> None:
  result = clear_inside_road([5000, 0, 9000, 0, 9000, 5000, 5000, 5000])
  assert isinstance(result, ActionClearArea)
  assert (result.get_position_x(), result.get_position_y()) == (10000, 0)


def test_moves_toward_a_blockade_that_is_out_of_range() -> None:
  result = clear_inside_road([15000, 0, 16000, 0, 16000, 5000, 15000, 5000])
  assert isinstance(result, ActionMove)


def test_uses_blockade_id_when_agent_stands_on_a_vertex() -> None:
  result = clear_inside_road([0, 0, 1000, 0, 1000, 1000, 0, 1000])
  assert isinstance(result, ActionClear)


def test_keeps_geometric_clear_when_the_radius_is_unavailable() -> None:
  result = clear_inside_road([9999, 0, 14000, 0, 14000, 5000, 9999, 5000], radius=0)
  assert isinstance(result, ActionClearArea)
