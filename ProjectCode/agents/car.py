from typing import List, Tuple, Optional

Position = Tuple[int, int]
TimedPosition = Tuple[int, int, int]  # (x, y, t)

class Car:
    def __init__(
        self,
        car_id: int,
        start: Position,
        intent: str,
        goal: Optional[Position] = None,
        priority: Optional[int] = None
    ):
        self.car_id = car_id
        self.start = start
        self.goal = goal
        self.priority = priority
        self.intent = intent   # "PARK" or "EXIT"
        self.path: List[TimedPosition] = []
        self.current_step = 0

    def has_goal(self) -> bool:
        return self.goal is not None

    def set_path(self, path: List[TimedPosition]):
        self.path = path
        self.current_step = 1 #check later if its supposed to be =0

    def has_path(self) -> bool:
        return len(self.path) > 0

    def is_finished(self) -> bool:
        return self.current_step >= len(self.path)

    def get_position_at_time(self, t: int) -> Optional[Position]:
        if not self.path:
            return None
        for x, y, time in self.path:
            if time == t:
                return (x, y)
        return None

    def step(self) -> Optional[Position]:
        if self.is_finished():
            return None
        x, y, _ = self.path[self.current_step]
        self.current_step += 1
        return (x, y)

    @property
    def current_position(self) -> Position:
        """
        Returns the car's current spatial position.
        If a path exists, derive from it.
        Otherwise, return the start position.
        """
        if self.path and self.current_step < len(self.path):
            x, y, _ = self.path[self.current_step]
            return (x, y)
        return self.start