#!/usr/bin/env python3

import heapq
import math


class SafePathPlanner:

    def __init__(self, length=90, width=20, resolution=1.0):
        """
        length, width: area dimensions
        resolution: grid size in meters
        """

        self.length = length
        self.width = width
        self.resolution = resolution

        self.cols = int(length / resolution)
        self.rows = int(width / resolution)

    # =========================
    # MAIN A* FUNCTION
    # =========================

    def compute_path(self, start, goal, obstacles):
        """
        start: (x, y)
        goal: (x, y)
        obstacles: list of (x, y, radius)
        """

        start_node = self._to_grid(start)
        goal_node = self._to_grid(goal)

        open_set = []
        heapq.heappush(open_set, (0, start_node))

        came_from = {}
        g_score = {start_node: 0}

        while open_set:

            _, current = heapq.heappop(open_set)

            if current == goal_node:
                return self._reconstruct_path(came_from, current)

            for neighbor in self._get_neighbors(current):

                if self._is_obstacle(neighbor, obstacles):
                    continue

                tentative_g = g_score[current] + 1

                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score = tentative_g + self._heuristic(neighbor, goal_node)
                    heapq.heappush(open_set, (f_score, neighbor))

        return []  # No path found

    # =========================
    # HELPERS
    # =========================

    def _to_grid(self, point):
        x, y = point
        return (int(x / self.resolution),
                int(y / self.resolution))

    def _to_world(self, grid_point):
        gx, gy = grid_point
        return (gx * self.resolution,
                gy * self.resolution)

    def _heuristic(self, a, b):
        return abs(a[0] - b[0]) + abs(a[1] - b[1])

    def _get_neighbors(self, node):

        x, y = node
        neighbors = []

        directions = [
            (1, 0), (-1, 0),
            (0, 1), (0, -1)
        ]

        for dx, dy in directions:
            nx = x + dx
            ny = y + dy

            if 0 <= nx < self.cols and 0 <= ny < self.rows:
                neighbors.append((nx, ny))

        return neighbors

    def _is_obstacle(self, grid_node, obstacles):

        wx, wy = self._to_world(grid_node)

        for ox, oy, radius in obstacles:
            dist = math.sqrt((wx - ox) ** 2 + (wy - oy) ** 2)
            if dist <= radius:
                return True

        return False

    def _reconstruct_path(self, came_from, current):

        path = [self._to_world(current)]

        while current in came_from:
            current = came_from[current]
            path.append(self._to_world(current))

        path.reverse()
        return path
