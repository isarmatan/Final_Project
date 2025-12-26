from typing import List
from generator.grid import Grid
from generator.cell import CellType
from collections import deque


class GridValidationError(Exception):
    """
    Raised when a grid fails validation.
    Contains a list of human-readable error messages.
    """

    def __init__(self, errors: List[str]):
        super().__init__("Grid validation failed")
        self.errors = errors


class GridValidator:
    @staticmethod
    def validate_basic_constraints(grid: Grid):
        """
        Validates the grid as a whole.
        Raises GridValidationError if validation fails.
        """
        errors = []

        entry_count = 0
        exit_count = 0
        parking_ids = set()
        parking_count = 0

        for x in range(grid.width):
            for y in range(grid.height):
                cell = grid.get_cell(x, y)

                if cell.cell_type == CellType.ENTRY:
                    entry_count += 1
                    if not grid.is_boundary_non_corner(x, y):
                        errors.append(
                            f"ENTRY at ({x},{y}) is not on a valid boundary cell"
                        )

                elif cell.cell_type == CellType.EXIT:
                    exit_count += 1
                    if not grid.is_boundary_non_corner(x, y):
                        errors.append(
                            f"EXIT at ({x},{y}) is not on a valid boundary cell"
                        )

                elif cell.cell_type == CellType.PARKING:
                    parking_count += 1

                    # Optional rule: parking should not be on boundary
                    if (
                        x == 0 or
                        x == grid.width - 1 or
                        y == 0 or
                        y == grid.height - 1
                    ):
                        errors.append(
                            f"PARKING at ({x},{y}) cannot be on grid boundary"
                        )

                    parking_id = cell.metadata.get("parking_id")
                    if parking_id is not None:
                        if parking_id in parking_ids:
                            errors.append(
                                f"Duplicate PARKING id '{parking_id}'"
                            )
                        parking_ids.add(parking_id)

        # Global requirements
        if entry_count == 0:
            errors.append("Grid must contain at least one ENTRY")

        if exit_count == 0:
            errors.append("Grid must contain at least one EXIT")

        if parking_count == 0:
            errors.append("Grid must contain at least one PARKING spot")

        if errors:
            raise GridValidationError(errors)
    
    

    @staticmethod
    def validate_connectivity(grid: Grid, errors: list): 
        ''''
        validates that paths are feasable (connected + clear path to exit/entry)
        '''
        DRIVABLE = {
            CellType.ROAD,
            CellType.ENTRY,
            CellType.EXIT,
            CellType.PARKING,
        }

        visited = set()
        queue = deque()

        # Find starting point
        for x in range(grid.width):
            for y in range(grid.height):
                if grid.get_cell(x, y).cell_type in DRIVABLE:
                    queue.append((x, y))
                    visited.add((x, y))
                    break
            if queue:
                break

        if not queue:
            errors.append("No drivable cells found in grid")
            return

        # BFS
        while queue:
            x, y = queue.popleft()

            for dx, dy in [(-1,0), (1,0), (0,-1), (0,1)]:
                nx, ny = x + dx, y + dy
                if not grid.in_bounds(nx, ny):
                    continue
                if (nx, ny) in visited:
                    continue
                if grid.get_cell(nx, ny).cell_type in DRIVABLE:
                    visited.add((nx, ny))
                    queue.append((nx, ny))

        # Check all entries and exits are reachable
        for x in range(grid.width):
            for y in range(grid.height):
                cell = grid.get_cell(x, y)
                if cell.cell_type in {CellType.ENTRY, CellType.EXIT}:
                    if (x, y) not in visited:
                        errors.append(
                            f"{cell.cell_type.name} at ({x},{y}) is not reachable via roads"
                        )
