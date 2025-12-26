from enum import Enum

class CellType(Enum):
    ROAD = 0
    PARKING = 1
    WALL = 2
    ENTRY = 3
    EXIT = 4


class Cell:
    def __init__(self, x: int, y: int, cell_type: CellType):
        self.x = x
        self.y = y
        self.type = cell_type

    def is_drivable(self) -> bool:
        return self.type in {
            CellType.ROAD,
            CellType.PARKING,
            CellType.ENTRY,
            CellType.EXIT
        }