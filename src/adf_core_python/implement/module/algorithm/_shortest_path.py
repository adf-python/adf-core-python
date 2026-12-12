import heapq
from collections.abc import Callable, Iterable
from itertools import count

from rcrscore.entities import EntityID


def dijkstra(
  source: EntityID,
  targets: set[EntityID],
  neighbors: Callable[[EntityID], Iterable[tuple[EntityID, float]]],
) -> tuple[list[EntityID], float]:
  """Return the path and cost to the first settled target."""
  if not targets:
    return [], float("inf")

  sequence = count()
  queue: list[tuple[float, int, EntityID]] = [(0.0, next(sequence), source)]
  distances = {source: 0.0}
  previous: dict[EntityID, EntityID] = {}

  while queue:
    current_distance, _, current = heapq.heappop(queue)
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
        heapq.heappush(queue, (new_distance, next(sequence), neighbor))

  return [], float("inf")
