# planning/single_agent_planner.py
import heapq
from typing import Dict, List, Optional, Tuple

Position = Tuple[int, int]
TimedPosition = Tuple[int, int, int]  # (x, y, t)


def manhattan(a: Position, b: Position) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def reconstruct_path(came_from: Dict[TimedPosition, TimedPosition], goal_node: TimedPosition) -> List[TimedPosition]:
    path = [goal_node]
    cur = goal_node
    while cur in came_from:
        cur = came_from[cur]
        path.append(cur)
    path.reverse()
    return path


def single_agent_a_star(
    start: Position,
    start_time: int,
    goal: Position,
    grid,
    reservation_table,
    max_time: int = 1000,
) -> Optional[List[TimedPosition]]:
    """
    Time-expanded A* for one agent.

    Args:
        start: (x, y)
        start_time: global time the agent starts moving
        goal: (gx, gy)
        grid: your Grid instance (must have in_bounds(x,y), get_cell(x,y))
        reservation_table: your ReservationTable (must have is_cell_free, is_edge_free)
        max_time: safety horizon to avoid infinite searches (esp. with 'wait')

    Returns:
        List of (x, y, t) from (start, start_time) to goal, or None if no path.
    """

    sx, sy = start
    gx, gy = goal

    # Validate start/goal are in bounds and drivable
    if not grid.in_bounds(sx, sy):
        return None
    if not grid.in_bounds(gx, gy):
        return None
    if not grid.get_cell(sx, sy).is_drivable():
        return None
    if not grid.get_cell(gx, gy).is_drivable():
        return None

    # Also ensure the start cell is not reserved at start_time
    if not reservation_table.is_cell_free(sx, sy, start_time):
        return None

    # open_set entries: (f, g, (x, y, t))
    open_set: List[Tuple[int, int, TimedPosition]] = []
    start_node: TimedPosition = (sx, sy, start_time)
    g_score: Dict[TimedPosition, int] = {start_node: 0}
    came_from: Dict[TimedPosition, TimedPosition] = {}

    start_h = manhattan((sx, sy), (gx, gy))
    heapq.heappush(open_set, (start_h, 0, start_node))

    closed = set()

    # 4-dir + wait
    moves = [(0, 1), (0, -1), (1, 0), (-1, 0), (0, 0)]

    while open_set:
        _, g, (x, y, t) = heapq.heappop(open_set)

        if (x, y, t) in closed:
            continue
        closed.add((x, y, t))

        # Goal condition: first time we reach (gx, gy)
        if (x, y) == (gx, gy):
            return reconstruct_path(came_from, (x, y, t))

        if t >= max_time:
            continue

        for dx, dy in moves:
            nx, ny = x + dx, y + dy
            nt = t + 1

            if not grid.in_bounds(nx, ny):
                continue

            # Static obstacles
            if not grid.get_cell(nx, ny).is_drivable():
                continue

            # Vertex constraint (next cell at next time)
            if not reservation_table.is_cell_free(nx, ny, nt):
                continue

            # Edge constraint (moving x,y -> nx,ny during t -> t+1)
            if not reservation_table.is_edge_free(x, y, nx, ny, t):
                continue

            neighbor: TimedPosition = (nx, ny, nt)
            tentative_g = g + 1

            # Standard A* relaxation
            if neighbor in g_score and tentative_g >= g_score[neighbor]:
                continue

            came_from[neighbor] = (x, y, t)
            g_score[neighbor] = tentative_g
            f = tentative_g + manhattan((nx, ny), (gx, gy))
            heapq.heappush(open_set, (f, tentative_g, neighbor))

    return None
