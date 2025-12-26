# core/simulation_core.py
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional
import random
from generator.cell import CellType
Position = Tuple[int, int]


@dataclass
class SimulationConfig:
    # max_steps: int
    planning_horizon: int
    goal_reserve_horizon: int
    arrival_lambda: float    # Poisson arrival rate (prob per timestep)
    
    max_arriving_cars: int = 0            
    initial_parked_cars: int = 0
    initial_active_cars: int = 0


class SimulationCore:
    """
    Discrete-time simulation orchestrator.

    Responsibilities:
    - Maintain global time
    - Initialize parked and active cars
    - Inject cars over time (Poisson arrivals)
    - Assign goals (via ParkingManager)
    - Trigger planning (via PriorityPlanner)
    - Advance cars along their planned space-time paths
    """

    def __init__(self, grid, parking_manager, priority_planner, config: SimulationConfig):
        self.grid = grid
        self.parking_manager = parking_manager
        self.priority_planner = priority_planner
        self.config = config

        self.time: int = 0
        self.active_cars: Dict[int, object] = {}      # car_id -> Car
        self.car_positions: Dict[int, Position] = {}  # car_id -> (x, y)

        # Metrics
        self.arriving_cars_created = 0
        self.total_arrived = 0
        self.total_planned = 0
        self.total_failed_plans = 0
        self.total_parked = 0
        

        self._initialize_cars()

    # -------------------------------------------------
    # Initialization
    # -------------------------------------------------

    def _initialize_cars(self):
        """Spawn initial parked and active cars at time 0."""

        # --- parked cars (static obstacles) ---
        for _ in range(self.config.initial_parked_cars):

            car = self.parking_manager.create_parked_car()
            pos = car.current_position

            self.parking_manager.mark_occupied(car, pos)
            self.priority_planner.reservation_table.reserve_goal(
                pos[0], pos[1], start_time=0, horizon=self.config.goal_reserve_horizon
            )
            self.total_parked += 1

        # --- active cars (planned at t=0) ---
        for _ in range(self.config.initial_active_cars):
            start = self._get_free_road_cell()
            if start is None:
                break
            car = self.parking_manager.create_active_car(start, intent = "EXIT")
            #self.priority_planner.reservation_table.vertex_reservations.add((car.current_position, 0))   #????? maybe needs to be removed
            self._handle_new_car(car)

    # -------------------------------------------------
    # Runtime helpers
    # -------------------------------------------------

    def _maybe_poisson_arrival(self):
        if self.arriving_cars_created >= self.config.max_arriving_cars:
            return
        
        free_entry = self._get_free_entry()
        if free_entry is None:
            return
        
        """Generate a new car according to Poisson arrival process."""
        if random.random() < self.config.arrival_lambda:
            car = self.parking_manager.create_active_car(free_entry)
            self.arriving_cars_created += 1
            self.car_positions[car.car_id] = car.current_position
            self._handle_new_car(car)

    def _handle_new_car(self, car):
        """Assign goal and plan for a newly arrived car."""
        self.active_cars[car.car_id] = car
        self.car_positions[car.car_id] = car.current_position
        self.total_arrived += 1

        # ✅ FIX: reserve start position at current time
        x, y = car.current_position
        self.priority_planner.reservation_table.vertex_reservations.add(
            (x,y, self.time)
        )


        goal = self.parking_manager.assign_goal(car, self.time)
        car.goal = goal

        if goal is None:
            self.total_failed_plans += 1
            return

        ok = self.priority_planner.plan_for_car(car, self.time)
        if ok:
            self.total_planned += 1
        else:
            self.total_failed_plans += 1

    def _advance_cars(self):   #needs fixing
        """Move active cars along their planned paths."""
        for car_id, car in list(self.active_cars.items()):
            # 1. If the car has no path, try to plan now
            if not car.has_path():
                ok = self.priority_planner.plan_for_car(car, self.time)
                if not ok:
                    # stay idle, retry in future timestep
                    continue

            # 2. Advance one step along the path
            pos = car.step()

            if pos is None:
                # path ended unexpectedly without reaching goal
                continue

            self.car_positions[car_id] = pos

            # 3. Check goal arrival
            if pos == car.goal:
                if car.intent == "PARK":
                    self.total_parked += 1
                    self.parking_manager.mark_occupied(car, pos)
                del self.active_cars[car_id]
                #del self.car_positions[car_id] ---> if we want to visualize without cars that already parked/exited


    def _get_free_entry(self):
        """Return a free entry cell (x, y) if one exists, else None."""
        for (x, y) in self.parking_manager.entry_cells:

            # spatial check
            if (x, y) in self.car_positions.values():
                continue

            # spatio-temporal check
            if not self.priority_planner.reservation_table.is_cell_free(x, y, self.time):
                continue

            return (x, y)

        return None

    def _get_free_road_cell(self):
        candidates = []

        for x in range(self.grid.width):
            for y in range(self.grid.height):
                cell = self.grid.get_cell(x, y)

                if cell.type != CellType.ROAD:
                    continue

                # spatial check
                if (x, y) in self.car_positions.values():
                    continue

                # temporal check
                if not self.priority_planner.reservation_table.is_cell_free(x, y, self.time):
                    continue

                candidates.append((x, y))

        if not candidates:
            return None

        return random.choice(candidates)
    # -------------------------------------------------
    # Public API
    # -------------------------------------------------

    def step(self):
        self._advance_cars()
        self._maybe_poisson_arrival()
        self.time += 1


    def run(self) -> Dict[str, int]:
        """Run the simulation."""
        while True:
            self.step()

                # early termination condition
    # FIXED CONDITION: 
            # If no one is moving AND we have reached our spawn limit
            # OR if you just want to stop when active_cars is empty:
            if not self.active_cars:
                if self.arriving_cars_created >= self.config.max_arriving_cars:
                    break
                # Optional: Add a check if arrival_lambda is 0
                if self.config.arrival_lambda == 0:
                    break

        return {
            "final_time": self.time,
            "total_arrived": self.total_arrived,
            "total_planned": self.total_planned,
            "total_failed_plans": self.total_failed_plans,
            "total_parked": self.total_parked,
            "active_cars": len(self.active_cars),
        }

    def get_positions_snapshot(self) -> Dict[int, Position]:
        """car_id -> (x, y) at current time"""
        return dict(self.car_positions)
