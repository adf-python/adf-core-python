import heapq
from collections.abc import Callable, Iterable
from itertools import count

from rcrscore.entities import EntityID


def shortest_path(
  source: EntityID,
  targets: set[EntityID],
  neighbors: Callable[[EntityID], Iterable[tuple[EntityID, float]]],
  heuristic: Callable[[EntityID], float] | None = None,
) -> tuple[list[EntityID], float]:
  """Use A* with an admissible heuristic, or Dijkstra when omitted."""
  if not targets:
    return [], float("inf")

  sequence = count()
  queue: list[tuple[float, int, float, EntityID]] = [(0.0, next(sequence), 0.0, source)]
  distances = {source: 0.0}
  previous: dict[EntityID, EntityID] = {}

  while queue:
    _, _, current_distance, current = heapq.heappop(queue)
    if current_distance > distances[current]:
      continue
    if current in targets:
      path = [current]
      while current in previous:
        current = previous[current]
        path.append(current)
      path.reverse()
      return path, current_distance

    for neighbor, weight in neighbors(current):
      new_distance = current_distance + weight
      if new_distance < distances.get(neighbor, float("inf")):
        distances[neighbor] = new_distance
        previous[neighbor] = current
        priority = new_distance
        if heuristic is not None and neighbor not in targets:
          priority += heuristic(neighbor)
        heapq.heappush(queue, (priority, next(sequence), new_distance, neighbor))

  return [], float("inf")
