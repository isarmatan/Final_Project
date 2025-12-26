import random
from generator.grid import Grid
from generator.cell import CellType
from generator.rules import GeneratorRules


class GenerationError(Exception):
    pass


class ParkingLotGenerator:
    def __init__(self, width: int, height: int, rules: GeneratorRules):
        if width < 5 or height < 5:
            raise GenerationError("Parking lot must be at least 5x5")

        self.width = width
        self.height = height
        self.rules = rules

    def generate(self) -> Grid:
        grid = Grid(self.width, self.height)

        self._generate_structure(grid)
        self._place_entries_and_exits(grid)
        self._place_parking_spots(grid)

        return grid

    # -------------------------------------------------
    # Structure generation
    # -------------------------------------------------
    def _generate_structure(self, grid: Grid):
        for y in range(self.height):

            # Top / bottom borders
            if y == 0 or y == self.height - 1:
                for x in range(self.width):
                    grid.set_cell(x, y, CellType.WALL)
                continue

            # Interior rows
            if y % 2 == 1:
                self._generate_road_row(grid, y)
            else:
                self._generate_parking_row_skeleton(grid, y)

    def _generate_road_row(self, grid: Grid, y: int):
        for x in range(self.width):
            if x == 0 or x == self.width - 1:
                grid.set_cell(x, y, CellType.WALL)
            else:
                grid.set_cell(x, y, CellType.ROAD)

    def _generate_parking_row_skeleton(self, grid: Grid, y: int):
        for x in range(self.width):
            if x == 0 or x == self.width - 1:
                grid.set_cell(x, y, CellType.WALL)
            elif x == 1 or x == self.width - 2:
                grid.set_cell(x, y, CellType.ROAD)
            else:
                grid.set_cell(x, y, CellType.WALL)  # placeholder

    # -------------------------------------------------
    # Entries and exits
    # -------------------------------------------------
    def _place_entries_and_exits(self, grid: Grid):
        candidates = []

        # Top border
        for x in range(1, self.width - 1):
            if grid.get_cell(x, 1).type == CellType.ROAD:
                candidates.append((x, 0))

        # Bottom border
        for x in range(1, self.width - 1):
            if grid.get_cell(x, self.height - 2).type == CellType.ROAD:
                candidates.append((x, self.height - 1))

        total = self.rules.num_entries + self.rules.num_exits
        if total > len(candidates):
            raise GenerationError(
                "Not enough valid border locations for entries/exits"
            )

        chosen = random.sample(candidates, total)

        for i, (x, y) in enumerate(chosen):
            if i < self.rules.num_entries:
                grid.set_cell(x, y, CellType.ENTRY)
            else:
                grid.set_cell(x, y, CellType.EXIT)

    # -------------------------------------------------
    # Parking placement
    # -------------------------------------------------
    def _place_parking_spots(self, grid: Grid):
        candidates = []

        for y in range(1, self.height - 1):
            if y % 2 == 0:  # parking rows only
                for x in range(2, self.width - 2):
                    if grid.get_cell(x, y).type == CellType.WALL:
                        candidates.append((x, y))

        if self.rules.num_parking_spots > len(candidates):
            raise GenerationError(
                f"Requested {self.rules.num_parking_spots} parking spots, "
                f"but only {len(candidates)} are possible in a "
                f"{self.width}x{self.height} parking lot."
            )

        chosen = random.sample(candidates, self.rules.num_parking_spots)

        for x, y in chosen:
            grid.set_cell(x, y, CellType.PARKING)
