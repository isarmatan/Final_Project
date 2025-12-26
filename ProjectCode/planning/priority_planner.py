'''
PriorityPlanner is not an algorithm in the heavy sense.
It is a policy layer.

Its responsibilities are:

1) Decide priority order

2) Call the single-agent planner

3) Reserve the resulting path

4) Attach the path to the car
'''

from planning.single_agent_planner import *

class PriorityPlanner:
    def __init__(self, grid, reservation_table, planning_horizon):
        self.grid = grid
        self.reservation_table = reservation_table
        self.planning_horizon = planning_horizon

    def plan_for_car(self, car, current_time):
        path = single_agent_a_star(
            start=car.current_position,
            start_time=current_time,
            goal=car.goal,
            grid=self.grid,
            reservation_table=self.reservation_table,
            max_time=self.planning_horizon
        )

        if path is None:
            return False

        car.set_path(path)
        self.reservation_table.reserve_path(path)

        gx, gy, gt = path[-1]
        if car.intent == "PARK":
            self.reservation_table.reserve_goal(gx, gy, gt)

        return True

